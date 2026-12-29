"""Manual, offline MCP stdio smoke test for issue #57.

Run from repository root: python tests/smoke_mcp_search.py
Uses the bundled seed and an ephemeral index; never uses the live DB,
independent eligibility submissions, or an LLM service.
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pxenrich.db import connect
from pxenrich.ingest.run_ingest import ingest_seed


async def check(path: str) -> None:
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PXENRICH_DB"] = path
    env["PXENRICH_MCP_TRANSPORT"] = "stdio"
    env.pop("ANTHROPIC_API_KEY", None)
    env.pop("OPENAI_API_KEY", None)
    params = StdioServerParameters(command=sys.executable,
                                  args=["-m", "pxenrich.mcp_server"],
                                  cwd=str(root), env=env)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = sorted(t.name for t in tools.tools)
            assert "find_proteomics_datasets" in names, names
            print("MCP handshake: OK; tools:", ", ".join(names))
            # Counts are specific to the pinned 101-record seed using rule:v0.1.
            for question, expected in (
                ("Is PXD999999 a breast cancer dataset?", 0),
                ("HER2-positive", 2),
                ("HER2-negative", 10),
                ("HER2-low", 0),
                ("without TNBC", 0),
            ):
                result = await session.call_tool("find_proteomics_datasets", {"query": question})
                if result.isError:
                    raise RuntimeError(result.content)
                data = json.loads(result.content[0].text)
                assert data["total_matches"] == expected, (question, data["total_matches"])
                print(f"{question}: {data['total_matches']} ({data['parsed']['mode']})")
            result = await session.call_tool("search_cancer_evidence", {
                "question": "Is PXD999999 a breast cancer dataset?"})
            if result.isError:
                raise RuntimeError(result.content)
            data = json.loads(result.content[0].text)
            assert data["answer"]["status"] == "insufficient_evidence"
            assert data["parsed"]["missing_accessions"] == ["PXD999999"]
            assert not data["records"]
            print("MCP search smoke: OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        path = str(Path(directory) / "seed.db")
        with connect(path) as conn:
            rows = ingest_seed(conn)
        conn.close()
        assert rows == 101, f"Seed fixture changed ({rows} records); review expected counts."
        asyncio.run(asyncio.wait_for(check(path), timeout=30))
