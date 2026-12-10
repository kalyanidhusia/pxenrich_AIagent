# pxEnrich project tracker

One local source of truth: `project_status.json`. The tracker is intentionally a lightweight, explicit evidence ledger, not a scientific scoring pipeline. It never runs pxEnrich, queries the network, reads private reviews, commits or pushes changes. Update status only after checking the actual evidence. Counts reflect recorded milestones and runs, not estimated effort or scientific accuracy.

## Setup

From the repository root, with a separate Conda environment (do not alter `pxenrich`):

```bash
conda env create -f tools/project_tracker/environment.yml
# If the roadmap environment already exists, reuse it instead.
conda run -n roadmap python tools/project_tracker/update_tracker.py render --update-readme
conda run -n roadmap python -m unittest discover -s tools/project_tracker -p 'test_tracker.py' -v
```

`render` without `--update-readme` only creates the files under `docs/project_tracker/`. With that flag, the script inserts/replaces one `project-tracker:start` / `project-tracker:end` block in the root README. The first insertion is before the existing Core principles section (or appended if it is absent). The root README shows the roadmap and aggregate progress only. The individual ten-PXD rows are retained in `docs/project_tracker/README.md` and the CSV export. The rest of README is preserved. Do not remove one marker without the other.

## Routine updates

Edit the JSON directly or use the CLI. `set-step`, `set-run`, `set-students` modify the manifest only; `render` refreshes the visible outputs. Supply a public-safe, specific evidence receipt (commit, result path, validation version, artifact hash or test receipt). Examples below are syntax examples, not assertions about completed work.

```bash
conda run -n roadmap python tools/project_tracker/update_tracker.py status
conda run -n roadmap python tools/project_tracker/update_tracker.py --help
# When the underlying output exists and has been checked, use the real evidence:
conda run -n roadmap python tools/project_tracker/update_tracker.py set-run PXD005554 pxenrich completed --evidence 'REPLACE with actual output path and commit SHA'
conda run -n roadmap python tools/project_tracker/update_tracker.py set-step comparison active --evidence 'REPLACE with actual comparison receipt'
conda run -n roadmap python tools/project_tracker/update_tracker.py set-students 6 7 --evidence 'REPLACE with latest verified aggregate tracker receipt'
conda run -n roadmap python tools/project_tracker/update_tracker.py render --update-readme
```

Milestone statuses: `reported`, `implemented`, `verified`, `active`, `pending`, `blocked`. Milestone IDs are in the manifest. `verified` means the explicitly stated acceptance gate was met, not overall validity of the system. The roadmap colors encode phases; text encodes status. Run fields and valid statuses:

| Field | Allowed statuses |
|---|---|
| `bigbio_artifact`, `hamlet_artifact` | unverified, reported, available, unavailable |
| `bigbio_validation`, `hamlet_validation` | unverified, not_evaluated, pass, pass_warning, fail, execution_error, unavailable |
| `pxenrich` | unverified, pending, completed, execution_error, unavailable |
| `scoring` | unverified, pending, completed, blocked |

An external validation outcome counts as completed only for pass, pass_warning or fail. Execution errors and unavailable files are distinct. Local reported results are not silently promoted to independently verified. The renderer does not validate your evidence text or automatically discover local outputs. Keep artifact and validation statuses consistent. The ten-PXD panel is fixed; do not add unrelated datasets to this tracker.

## Output

- `docs/project_tracker/pxenrich_roadmap.svg`: GitHub image, vector export
- `docs/project_tracker/pxenrich_roadmap.png`: 300 DPI image
- `docs/project_tracker/README.md`: standalone dashboard
- `docs/project_tracker/STATUS.md`: evidence and acceptance gates
- `docs/project_tracker/milestones.csv`, `comparison_status.csv`: editable-data exports (edit the JSON source instead)
- `docs/project_tracker/roadmap_config.json`: generated renderer input

The renderer is adapted from the supplied roadmap_tool.zip. The v1.1 tracker caps label tilt at 20 degrees, preserves explicit line breaks, puts the status on a separate unsplit line, and uses a gently smoothed spline (s=0.04 in unscaled coordinates) with a curvature guard and clamped-spline fallback. Optional manifest `visual` settings `max_tilt_deg` and `spline_smoothing` override those defaults. Optional `display_label` on a step controls figure wording without changing the milestone description. PNG/SVG generation was tested in the build environment; local macOS rendering may differ slightly with dependency versions. No scientific data, credentials or student-level scores should be added to the public tracker.
