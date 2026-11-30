# Input preflight

Both selected Hugging Face Parquet splits contain 250 rows and exactly match the official BIG-Bench Hard JSON inputs/targets, including order. Revisions, sizes and SHA-256 hashes are recorded in data/input-manifest.json. The official publisher's MIT license is retained in licenses/BBH-MIT.txt. Raw caches stay outside Git.

The first preflight assumed every navigation question included “Always face forward.” It failed before cohort output or any inference. Inspection found optional framing and explicit turns in the released pool. The parser was expanded before the experiment freeze to support turns, relative directions and forward movement without an explicit direction. Both independently written task oracles now agree with all 500 released labels. The first failed traceback remains in the private acquisition ledger.

Questions are selected by sorting SHA-256 of the fixed namespace, task and exact input string, taking the first64 per task. The first32 are train and the next32 test. This yields128questions and384original/variant inputs. No model outcome has been generated, inspected or used for selection.

Truth-chain variants rename entities consistently or reverse the order of premises while preserving their dependencies. Navigation variants split a move or append an opposite pair of relative displacements. Two independent oracles verify every selected variant preserves its source task label. The test split evaluates new local questions using these same registered transformation families; it does not establish generalization to unseen tasks, transformations or pretraining data.

The native driver filters missing model answers before evaluation. This project must retain those statuses and both conditional native-style consistency and all-input coverage; it must not quietly drop the fixed cohort or treat two missing answers as model agreement. No such missing-answer result is claimed before inference.
