# Executable explanation consistency — source and feasibility decision

The selected foundation is *Code as Explanations: Executable and Verifiable LLM Explanations*, arXiv2611.14704v1, by Nhi Nguyen, Shauli Ravfogel and Rajesh Ranganath. The exact 30-page PDF, all 2,006 physical newline-delimited text lines and all 11 numbered figures have been read. The pinned repository is `rajesh-lab/code-as-explanations` at `4cb7e661d314df71c25419fa780a317ffe501160`; all ten tracked paths have been read or visually inspected. Its source is MIT licensed. No source driver, provider client or generated program has been executed.

## What the paper and implementation establish

The paper defines consistency as agreement between a program and a target model on held-out inputs. Candidate programs are generated from training examples and selected by training consistency. Behavioral agreement does not establish that a program recovers the model's internal computation. The full study uses eight tasks, large code-capable models, up to 100 candidates and long generation limits; its reported 2–10 hours on 2–4 A100s per model/task/seed is outside this laptop reproduction's scope.

The native driver removes missing model answers before splitting/evaluation. An exploratory concern about `compute_accuracy` comparing two None values is therefore not an established bug in that driver and will not be presented as one. Generated-code failure, parse failure, valid model disagreement and task incorrectness must remain separate statuses.

`run_code_safe` is an ordinary Python subprocess with a one-second timeout. Its name does not demonstrate isolation from files or the network. Any generated-code evaluation here needs a checked restricted execution path before natural outputs are run. No paid Claude client will be invoked.

Two source discrepancies are retained rather than resolved by assumption: the README opening says ICML2026 while the paper/its citation say NeurIPS2026; Figure8 displays positive top-row ridge R² labels for Gemma and Qwen despite surrounding text/caption saying all are negative. Neither discrepancy is a new reproduced empirical finding.

## Proposed bounded experiment

Question: does selecting an explanation using its agreement with the target model on meaning-preserving input variants improve held-out model tracking, compared with selection on original inputs alone? A program and the target model may react differently to an equivalent input. We must measure target-model drift separately rather than assume that task invariance implies model invariance.

Use two structured source tasks, Navigate and Web of Lies. Acquire the pinned `lukaemon/bbh` inputs used by the author driver and verify identity/schema/licensing first. A deterministic SHA-selected 64-question sample per task, split into 32 train/32 test before inference, is a proposed laptop-scale scope; the final protocol must freeze exact IDs and all changes before any natural outputs are generated. The full released pools stay in the acquisition ledger; no outcome-based query removal is allowed.

Candidate variants are task-meaning-preserving operations with an independent task oracle: consistent entity renaming and statement reordering for truth chains; step splitting and cancelling displacement for navigation. Preflight must verify grammar support and exact label preservation, using independently written checks. Unsupported transformations must be resolved before the freeze or explicitly recorded without quietly replacing difficult questions.

The available local `qwen2.5-coder:14b-instruct` model is Q4_K_M, digest `9ec8897f747e246e970bc5cfdda85d22f1123dc2e3d34978a010a75968716849`. This is a quantized 14B pilot, not the paper's Qwen32B reproduction. The intended budget is 384 target answers (128 originals plus two variants per input) and twelve code candidates (six per task). Proposed generation caps are 256 tokens per target answer and 1,024 per program, with explicit seed/context/temperature settings fixed in the protocol. No paid API or additional model download is needed.

Compare original-input consistency selection, augmented-input consistency selection, invariance-only selection, and a training-selected constant-output control. All selectors receive the same generated candidates and target observations; unused observations count toward the same acquisition budget. Report selected ties using a fixed rule, not test outcomes. Preserve the native conditional agreement measure alongside all-input validity/coverage and a strict score where missing target/program answers do not count as agreement. The final primary threshold and paired interval must be fixed before inference, not chosen from pilot outcomes.

## Application and design intent

Counterexample Desk should show the original question, a mathematically equivalent variant, the actual model decisions and the executed program outputs. The useful action is to export a source-bound discrepancy report or replay the comparison with the checked local consumer. Every displayed decision must come from saved results. A hand-authored illustration, a new manual input and a measured model outcome need distinct labels.

Use a short opening with the question, actual finding and one working comparison; keep source code, full tables and methods in disclosures. The interface should explain the four possible behaviors (both stable, only model changes, only program changes, both change) through an animated state diagram and actual cohort charts. Its direction must differ from Answer Budget's celadon document tray. The UI contract and input/experiment protocol remain to be written after acquisition and execution preflight.

## Current boundary

Full paper/source reading is complete. Dataset acquisition, execution-isolation preflight, frozen protocol, natural inference, independent validation, fresh reproduction, website, publication and outreach are not complete. No natural outcome, model quality, improvement, admission eligibility or recruiting availability is inferred from this feasibility document.
