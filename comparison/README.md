# pxEnrich comparative evaluation

This directory contains the datasets, evidence and methods used
to evaluate pxEnrich against existing proteomics metadata resources.

## What we are comparing

- **pxEnrich:** evidence-linked biological assertions with explicit
  uncertainty and abstention.
- **BigBio:** existing community SDRF annotations.
- **HAMLET:** existing agent-generated SDRF artifacts.
- **sdrf-pipelines:** structural validation of SDRF files, not a
  competing metadata extraction system.
- **sdrf-skills:** a prospective comparator if reproducibly executed.

## Experiments

| Experiment | Purpose | Location |
|---|---|---|
| A / A-extended | Historical artifact comparison, extended to ten PXDs | [SDRF comparison](sdrf_tools/) |
| B | Development and engineering stress tests | [Benchmark panel](panel/benchmark_panel.md) |
| C | Independent biological evaluation | [Validation criteria](validation_set/ELIGIBILITY_CRITERIA.md) |

The retrospective comparison includes 20 external SDRFs and ten
pxEnrich input records. It evaluates descriptive metadata coverage
and structural validity. Biological correctness has not been scored.

The comparison figure is a draft. Historical SDRF validity does not
establish biological accuracy or current algorithm performance.

## Reproducibility

- [Locked comparison protocol](sdrf_tools/COMPARISON_PROTOCOL.md)
- [Source repository pins](sdrf_tools/retro10/SOURCE_PINS.txt)
- [External artifact manifest](sdrf_tools/retro10/artifact_manifest.tsv)
- [Artifact checksums](sdrf_tools/retro10/SHA256SUMS)
- [Structural validation results](sdrf_tools/retro10/validation_results.txt)

## Student eligibility review

If you are completing an independent eligibility assignment,
do not inspect comparator outputs or automatic prescreen labels.

Follow the [student start page](../docs/ELIGIBILITY_REVIEW_START_HERE.md).
Your assignment files will be provided privately after practice and
instructor authorization.
