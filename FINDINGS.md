# Same candidates, no selection gain

The variant-aware selector and original-input selector chose the same tied candidate sets in this frozen run. Their primary held-out tracking difference is **0.00 percentage points**, with a paired question-bootstrap interval of **[0.00, 0.00] pp**. The registered improvement criterion was not met. This degenerate interval describes the identical paired outcomes in this candidate pool; it does not establish that variants cannot help other models or tasks.

This is a two-task, quantized-model adaptation of *Code as Explanations*, not the paper's eight-task reproduction or a reconstruction of internal model reasoning. The target is pinned Qwen2.5-Coder 14B Instruct Q4_K_M under Ollama 0.17.4. All 384 target responses and twelve code generations were retained before program execution. No scored pilot, candidate replacement, refinement or fresh model rerun was used.

## What the selectors actually selected

| Task | Original selector | Variant-aware selector | Strict held-out tracking | Constant control |
|---|---|---|---:|---:|
| Navigate | code-00, code-01, code-02 | code-00, code-01, code-02 | 22.92% | 42.71% |
| Web of Lies | All six candidates | All six candidates | 0.00% | 34.38% |
| Equal task mean | — | — | 11.46% | 38.54% |

The task mean is lower than the training-selected constant control by 27.08 points. Selector ties are averaged, not resolved using test performance. Failed candidates remain in the pool. Several generations have identical code, but none was removed or replaced. The invariance-only selector also has 22.92% Navigate and 0.00% Web of Lies held-out tracking.

Strict tracking asks whether a valid program answer agrees with a valid saved model answer. An invalid target or program contributes zero, including invalid/invalid. Gold task correctness is a separate secondary measure and is not used to select explanations.

## Execution failures and coverage

Twelve programs were each run on the three input versions of their task's 64 questions: **2,304 program executions** across training and test. There were 468 successful executions and 1,836 program errors: 1,008 KeyError, 729 ValueError and 99 IndexError. Those are recorded runtime categories, not inferred causal diagnoses. A successful Python execution is also distinct from obtaining a parsable Yes/No answer.

On held-out inputs, the target supplied valid answers for 83/96 Navigate inputs and 76/96 Web of Lies inputs. Its strict task correctness was 71/96 and 75/96 respectively. Missing or unparsable model outputs remain in every declared denominator.

The five stability categories compare original/variant answer pairs: both stable, model changes only, program changes only, both change, or an invalid pair. The augmented-selected Navigate candidates yield 72 both-stable, six model-only, six program-only and 108 invalid observations; the Web of Lies ties yield six both-stable and 378 invalid observations. These counts include every selected tied candidate. They are not counts of distinct questions or independent model runs.

The six valid Navigate program-only comparisons provide useful inspection cases: the task label is unchanged, the saved model answer is stable, and the generated program changes its answer. They do not establish why the target model answered as it did. The opening illustration is a post-run choice among those comparisons and is labeled accordingly.

## What was checked

The cohort contains 64 questions per task, with 32 training and 32 test questions each, selected from the pinned publisher pools by the registered SHA rule. Each original has two meaning-preserving variants. Two independent task implementations agree on all 500 source labels and all 384 selected inputs. No model outcome was inspected before terminal collection.

The prospective scientific freeze protects 35 input and implementation files. The first collection manifest protects 794 files; the first-output manifest protects 796 collection/execution files before validation and fresh replay. The independent validator verifies all 396 raw responses and independently reconstructs selection, ties, denominators, stability, correctness and the 10,000-draw bootstrap.

Fresh execution reproduced all twelve programs' complete execution records, predictions and summary exactly, with **zero target-model calls**. The source-bound review export was also checked against the actual study and replayed: the selected saved model answers are Yes/Yes and program answers Yes/No, and both fresh program executions match.

## Limits and next use

The two tasks, small candidate pool, quantized local model, output caps, strict native parsing and restricted executor limit the result. This is one fixed collection, not model-repeatability evidence. Behavioral agreement is not proof of internal faithfulness; stable agreement can occur for incorrect answers too. Generated programs were not silently repaired after observing failures.

A useful next experiment would prospectively vary the example or program-generation contract with an equally informed control and a fresh evaluation cohort. That is a proposal, not an executed improvement. The application instead makes this completed run inspectable: exact input changes, saved predictions, real failures and an export that another researcher can replay.
