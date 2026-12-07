#!/usr/bin/env python3
"""Rewrite the tracker block in submissions/README.md (between tracker markers).

Blinding rules enforced here:
  * Reads ONLY the CI job conclusion of the schema hard-gate (job name 'score'
    in the 'Benchmark submissions' workflow). Never reads harness agreement,
    match scores, or any label content.
  * Touches nothing but the marker block in submissions/README.md.
"""
import glob, json, os, re, urllib.request
from datetime import datetime, timezone

REPO = os.environ.get("GITHUB_REPOSITORY", "kalyanidhusia/pxenrich_AIagent")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = "submissions/README.md"
REQUIRED_FILES = 1  # calibration phase: 1 JSONL. Set to 3 for the Dec 5 full deliverable.

STUDENTS = [  # folder, display name
    ("andrew-martin", "Andrew Martin"),
    ("ben-nance", "Ben Nance"),
    ("colson-sipe", "Colson Sipe"),
    ("josiah-duvalin", "Josiah Duvalin"),
    ("micah-kelley", "Micah Kelley"),
    ("nathanael-williams", "Nathanael Williams"),
    ("oliver-pham", "Oliver Pham"),
]
L_DONE = "✅ in the adjudication queue — great work!"
L_RECEIVED = "📬 received — thank you!"
L_TWEAK = "🔧 minor format tweak needed — check CI details"
L_PROGRESS = "🌱 in progress"


def api(path):
    headers = {"Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    folders = {f for f, _ in STUDENTS}
    status = {}

    # Merged submissions already on main
    for folder in folders:
        if glob.glob(f"submissions/{folder}/*.jsonl"):
            status[folder] = L_DONE

    # Open PRs
    try:
        prs = api(f"/repos/{REPO}/pulls?state=open&per_page=50")
    except Exception:
        prs = []
    for pr in prs:
        try:
            files = api(f"/repos/{REPO}/pulls/{pr['number']}/files?per_page=100")
        except Exception:
            continue
        per_folder = {}
        for f in files:
            parts = f["filename"].split("/")
            if parts[0] == "submissions" and len(parts) > 2 and parts[1] in folders:
                per_folder[parts[1]] = per_folder.get(parts[1], 0) + 1
        if not per_folder:
            continue
        conclusion = None  # schema hard-gate only — never the harness report
        try:
            checks = api(f"/repos/{REPO}/commits/{pr['head']['sha']}/check-runs")
            runs = [c for c in checks.get("check_runs", []) if c.get("name") == "score"]
            if runs:
                conclusion = runs[0].get("conclusion")
        except Exception:
            pass
        for folder, nfiles in per_folder.items():
            if status.get(folder) == L_DONE:
                continue
            if conclusion == "success" and nfiles >= REQUIRED_FILES:
                status[folder] = L_DONE
            elif conclusion in ("failure", "action_required"):
                status[folder] = L_TWEAK
            else:
                status[folder] = L_RECEIVED

    done = sum(1 for f in folders if status.get(f) == L_DONE)
    blocks = done * 20 // len(STUDENTS)
    bar = "█" * blocks + "░" * (20 - blocks)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    rows = "\n".join(
        f"| {name} | {status.get(folder, L_PROGRESS)} |" for folder, name in STUDENTS
    )
    block = (
        "<!-- tracker-start -->\n"
        "```\n"
        "Training ─▶ Quiz ─▶ Calibration ─▶ Full benchmark ─▶ Adjudication ─▶ v1.0 ─▶ 📄 Publication\n"
        "```\n\n"
        f"**Team progress:** `{bar}` **{done} / {len(STUDENTS)}** in the adjudication queue\n\n"
        "| Curator | Status |\n| :--- | :--- |\n"
        f"{rows}\n\n"
        f"*Every label you commit becomes part of a citable, versioned scientific "
        f"reference standard — the journey ends with your name on it.* "
        f"_(auto-updated {now})_\n"
        "<!-- tracker-end -->"
    )

    text = open(README, encoding="utf-8").read()
    new = re.sub(r"<!-- tracker-start -->.*?<!-- tracker-end -->", block, text, flags=re.S)
    if new != text:
        open(README, "w", encoding="utf-8").write(new)
        print("tracker updated")
    else:
        print("no change")


if __name__ == "__main__":
    main()
