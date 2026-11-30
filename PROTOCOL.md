# Counterexample Desk: prospective experiment

Status: specified before natural inference; not yet sealed for collection. The collection gate requires committed producer, analyzer, independent validator, model/input manifests, authored tests and a SHA manifest. Until then, no natural model calls are permitted.

## Question and scope

Does training-time agreement on meaning-preserving variants select executable explanations that track a target model better on held-out inputs? This is a two-task, quantized-14B adaptation of *Code as Explanations*, not its eight-task reproduction or an account of the model's internal reasoning.

The immutable cohort contains 64 Navigate and 64 Web of Lies questions, selected by the SHA rule in the input manifest from the publisher's full 250-row pools. The first 32 per task are training; the other 32 are test. Each has an original and two task-preserving variants. Two independent task implementations must continue to agree on all 500 source labels and all 384 selected inputs. No question is removed because the model is wrong, missing or difficult to parse.

## Acquisition budget

Use only the installed model and runtime pinned in `data/model-manifest.json`. Acquire exactly 384 target responses, then twelve code responses. Target requests follow cohort array order, then variant order. Each task has two prompt groups with three independently seeded generations per group. No refinement, outcome-dependent replacement, silent retry or extra candidate is allowed.

Target seed is 170100 plus the zero-based request index. Code seed is 171000 plus the zero-based code request index. Use the manifest's exact sampling settings, including context 8192 and output caps 256 for targets and 1024 for code. Keep raw response bodies, finish reasons, timing and token counts. A transport failure stops collection and is recorded; resuming must preserve completed requests without repeating them. A malformed or length-truncated natural response remains an outcome, not a transport failure.

The author-pinned task prompt and QA constructor are loaded as AST-selected pure functions. Target outputs use the author's final-answer extraction and exact normalized Yes/No matching. Code extraction uses the author's parser. Code prompts use only training originals and their actual model answers; missing answers are excluded from examples and their exclusion is recorded. Require at least twelve valid training originals per task; otherwise stop code generation and report feasibility failure for the study without replacement questions. Select each group's twelve examples with NumPy RandomState seed 1701, iterating tasks in cohort order and using the native constructor. The three candidates in a group see the same examples. Publish example IDs and exact prompt hashes.

Programs receive the author's `process_input` transformation (including removing `Question: ` for Web of Lies). Execute every extracted candidate on all three inputs of its task's 64 questions using the frozen restricted executor. Preserve unsupported code, exceptions, resource failures and unparsable outputs separately. Never silently rewrite a generated program. Raw program strings are parsed with the native final-answer/full-text and Yes/No matching functions.

## Selection and controls

All six generated candidates per task are retained in the shared pool, including failed candidates. Training scores are exact rational counts; retain all maximal ties, and average their held-out scores rather than pick a test winner.

1. Original selector: fraction of 32 training originals whose valid program answer equals the valid model answer.
2. Augmented selector: fraction of all 96 training inputs with valid program/model agreement. This is the proposed intervention.
3. Invariance selector: fraction of 64 training original/variant pairs where both valid program answers are equal. It does not inspect the model answer when scoring stability, but uses the same candidate pool and acquisition budget.
4. Constant control: choose Yes or No by maximal strict agreement with all 96 training model answers, retaining a tie. Constants are reported separately from generated candidates and have the same held-out denominator.

An invalid target or invalid program output contributes zero agreement, including invalid/invalid. A missing candidate has zero selection score and zero test score; if all candidates fail, preserve their tie and report zero utility rather than dropping the task.

## Primary endpoint and uncertainty

The primary endpoint is augmented-minus-original selection in strict held-out tracking, in percentage points. Each held-out question contributes its mean agreement over its three inputs and all selected tied candidates. Average the 32 question values within each task, then give the two tasks equal weight. Success requires mean gain at least 3 percentage points, a paired 95% percentile-bootstrap lower bound strictly above zero, and mean original-input tracking no lower than the original selector. Failure of any condition means the registered improvement criterion is not met.

Bootstrap 10,000 paired query-cluster resamples using NumPy RandomState seed 1702, sampling 32 test question indices with replacement independently within each task. Keep all three variants and selector ties together; selection is fixed from training and is not refitted on test bootstrap samples. Report percentile bounds at 2.5 and 97.5. Report task-specific results, all ties, coverage, native conditional agreement on valid model targets, task correctness and both control comparisons as secondary measures. Do not promote a favorable secondary comparison to primary.

For each selected explanation, report the four valid-answer stability states across original/variant pairs: both stable, only model changes, only program changes, both change. Invalid pairs form a fifth explicit category. These describe behavior; they do not prove faithfulness to an internal mechanism. No label-based intervention or test-driven selection is allowed.

## Validation and reproduction

Before inference, authored fixtures must test missing/missing exclusion, tie averaging, denominator retention, known positive and negative paired differences, selection isolation from test labels and source identity checks. An independently implemented validator must rebuild predictions, selection and metrics from saved raw responses and execution records. Fresh reproduction means re-executing every retained program on the frozen inputs and rebuilding all metrics; it is distinct from fresh target-model inference. No fresh model rerun is planned, so no model-repeatability claim is supported.

Release only after source and scientific-input seals, independent validation, fresh program replay, a useful source-bound export application, UI/component checks, publication verification and private outreach drafting. Evidence must distinguish authored examples, measured results, post-hoc illustrations and new manual inputs. Publication must not contain local secrets, private correspondence or the full research workspace.
