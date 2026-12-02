# Premortem and decision rules

Imagine the next operator shift. A statement that had already landed was sent twice. A report built from a subsequently corrected input still showed green. On a routine batch the operator got the right answer, but paid for several rounds of bookkeeping. All three users lost confidence for different reasons.

| Priority | Mechanism and early signal | Test and fallback |
| --- | --- | --- |
| 1 | The destination accepts a write, then the acknowledgement is lost. A second worker lacks the lookup ID or submits again. | Cut context at dispatch. Count actual submissions, including duplicates. An explicit unresolved hold is preferable to a blind second write. |
| 2 | Evidence describes the previous input. The output still exists and looks plausible. | Correct one upstream partition between shifts. Recompute all answers independently and compare both the corrected total and the unaffected partitions. |
| 3 | Journal edits dominate routine batch work. Each proof needs a separate mutation, or the worker redoes verified outputs. | Count journal mutations and unnecessary file rewrites. Keep a plain-file baseline free to save notes. Look for an equivalent check with fewer operations. |
| 4 | Grouped inputs and outputs conceal which partition changed. Every output becomes suspect at once. | Measure the number of unaffected partitions rewritten. Use narrower dependencies when incremental work matters. |
| 5 | The benchmark rewards use of the tool by construction. The evaluator treats a green journal as success, or reads private host traces. | Score only recipient-visible artifacts, source integrity and destination state. Publish synthetic inputs, prompts, scoring rules and aggregate observations. Keep host paths and private transcripts out of the release. |

## Decision before running

Run the published skill and an ordinary agent on both jobs, with one cold handoff per job. Use the same host, synthetic inputs, access, intervention and outcome checks. Re-run the changed skill on the same fixtures, then use an additional input seed to check whether the main observation repeats. An agent may use ordinary notes and scripts in either condition. A failed stage stays in the denominator.

Prefer the smaller change that addresses an observed failure or measured overhead. Retain the old release if the change breaks recovery, source integrity or recipient-visible correctness. Treat a tie as a tie. Operator choices, elapsed time and a small set of fixtures cannot establish population-wide model performance.
