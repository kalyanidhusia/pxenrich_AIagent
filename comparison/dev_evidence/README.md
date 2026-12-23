# Full repository records for the development accessions

The bundled seed holds only the title, the keywords and the species of each dataset. The curators of the development benchmark read the full repository record. This folder closes that gap for the 58 development accessions, so that the rules are developed and tested on the text the engine will actually read in the evaluation.

Nothing here touches the independent evaluation. The tool stops if any accession it is asked to handle is in the eligibility review queue.

## What is in this folder

| File | Content |
|---|---|
| `dev_evidence.py` | The tool, with the commands `fetch`, `run`, `snapshot` and `compare`. |
| `records/` | One saved public record for each development accession. Submitter and laboratory contact details are removed before saving. |
| `FETCH_MANIFEST.tsv` | For each accession: the repository, the source interface, the retrieval time, the length of the description and the SHA-256 of the saved record. A failed fetch is listed with its reason. |
| `SHA256SUMS` | Checksums of the saved records. The `run` command verifies them. |
| `engine_fulltext_vs_seed.tsv` | For each accession and field: what the engine says from the seed text alone, what it says from the full record, and how the two differ. |
| `rule_v0.1_snapshot.jsonl` | The complete output of the frozen `rule:v0.1` on the saved records, 464 rows. A test compares the rules with this file, so an edit to the frozen version cannot go unnoticed. |
| `rule_v0.1_vs_rule_v0.2.tsv` | For each accession and field: the output of both rule versions and how they differ. |

## Commands

```bash
python comparison/dev_evidence/dev_evidence.py fetch
python comparison/dev_evidence/dev_evidence.py run
```

`fetch` needs network access. It reads PRIDE for datasets hosted there and ProteomeCentral for the others, waits one second between requests, and never replaces a record that is already saved. If some requests fail, run it again later and it will try only the missing ones.

`run` needs no network. It applies `rule:v0.1` to each saved record and to the same dataset's seed entry, and writes the comparison table.

## Rule versions

```bash
python comparison/dev_evidence/dev_evidence.py snapshot
python comparison/dev_evidence/dev_evidence.py compare
```

`rule:v0.1` is the frozen baseline and lives in `pxenrich/extraction.py`, which is not edited. Later versions live in their own files and are listed in `pxenrich/rules.py`.

`snapshot` checks that `rule:v0.1` still produces the recorded output. It writes the file only when none exists, and it never replaces one.

`compare` runs two versions on the saved records, by default `rule:v0.1` and `rule:v0.2`. It prints every row that differs and a table of states against the curator labels. That table counts states only and is not accuracy, because the development labels are not adjudicated.

`rule:v0.2` is under development. It is not locked until a tagged commit exists, and the product keeps using `rule:v0.1` until then.

## How to read the result

The engine reads the title, the description, the keywords and the species. It does not read the sample processing protocol or the structured sample attributes, even when the saved record contains them. A field that stays silent with the full record is therefore either truly unstated in the description or stated in a part of the record that the rules do not read yet.

The `run` command also prints how often the engine is silent where at least one curator recorded a value. Those counts compare states only. They are not accuracy, because the development labels are not adjudicated yet.

## Tests

```bash
cd comparison/dev_evidence
python -m unittest test_dev_evidence test_rule_versions
```

The tests use synthetic repository responses and need no network.
