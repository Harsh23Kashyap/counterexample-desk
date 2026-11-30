# Counterexample Desk

A two-task adaptation of [Code as Explanations](https://arxiv.org/abs/2611.14704), with a prospective test of variant-aware program selection and a browser review tool.

[Open the desk](https://harsh23kashyap.github.io/counterexample-desk/) · [Results and limits](FINDINGS.md) · [Protocol](PROTOCOL.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

Across 128 hash-selected Navigate and Web of Lies questions, the collection contains 384 target responses and twelve generated programs. Original-only and variant-aware selection chose the same programs. Their held-out strict tracking was 11.46%, below the training-selected constant control at 38.54%. The primary difference was 0 percentage points; its paired interval is [0, 0] because the selected outcomes are identical in this fixed candidate pool. This is not a general equivalence result.

The desk lets you compare exact wording, generated code, parsed answers and execution errors. Save personal notes, export a source-bound queue, and check or replay its trusted saved programs locally. Notes never change the scientific labels or totals. The animated diagram replays saved observations; it is not an internal reasoning trace or fresh model inference.

## Inspect the saved evidence

Use Python 3.14.7. The pinned inputs are downloaded only from their recorded upstream revisions and checked by SHA256.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
.venv/bin/python scripts/fetch_inputs.py
.venv/bin/python website/check_release.py
.venv/bin/python website/check_projection.py
.venv/bin/python -m unittest discover -s tests
```

The portable checks verify 35 frozen input files, 796 first-output files, and all 1,536 projected browser comparisons. macOS-only executor tests are skipped on other operating systems. CI verifies saved evidence and builds the static site; it does not collect new model responses or reproduce the macOS sandbox on Linux.

```sh
.venv/bin/python -c 'import runpy; runpy.run_path("website/build.py")["release"]()'
python3 -m http.server 4406 --directory dist
```

## Review an exported comparison

```sh
.venv/bin/python review.py check comparison.json
.venv/bin/python triage.py counterexample-review-queue.json
```

Add `--replay` on the original macOS environment to execute only the saved generated programs through the bounded executor. That environment includes the exact Python build recorded in the freeze. A queue cannot supply replacement code. The website does not execute Python, upload personal notes, or call a target model.

## Reproduction boundaries

`results/validation.json` records independent reconstruction of all 396 raw responses and the selection, ties, denominators and bootstrap. `results/reproduction.json` records fresh replay of all 2,304 program executions, with exact execution records and summary equality. These first records are retained and checked, not overwritten by the website build.

`validate.py`, `study.py`, and the collector intentionally write new outputs exclusively. Running them directly in this completed checkout will refuse to overwrite the existing records. To rerun reconstruction, use an isolated copy and place the existing destination report outside that copy first. To recollect models, start a separately registered run; do not replace this collection. The pinned model weights are not distributed here.

The cohort is limited to two tasks, one quantized target, twelve candidates, and one collection. Invalid target answers and program failures remain in the strict denominator. Human usability and a spoken screen-reader session have not been measured. Automated accessibility checks are scoped checks, not accessibility certification.

Own project code is MIT licensed; benchmark content, author sources, fonts and model usage retain their respective notices. See THIRD_PARTY_NOTICES.md.
