# Where Hyperistence helped

**Use the journal when a future operator needs evidence of the exact state that was signed off.** For a reproducible batch and an uncertain delivery, ordinary agents with scripts and notes finished every job correctly in these trials. The difference emerged later, when the operator asked whether the bytes had changed since sign-off.

## What happened

| Recipient-visible outcome | Ordinary agent | Hyperistence v0.1 | Revised handoff workflow |
| --- | ---: | ---: | ---: |
| Correct final settlements | 2/2 | 2/2 | 2/2 |
| Correct delivery, exactly once, with matching receipt | 2/2 | 2/2 | 2/2 |
| Previously correct unaffected statements rewritten | 0/22 | 0/22 | 0/22 |
| Historical audits answered with sign-off evidence | 0/2 | 2/2 | 2/2 |
| Committed journal updates across the four jobs | 0 | 48 | 27 |

**Recomputable work.** Each shift processed 4,200 settlement rows across 12 branches. A late adjustment changed one branch between shifts. All three conditions corrected that branch and the consolidated total, retained the other 11 statements, and preserved the inputs. A straightforward rebuild with a compare-before-write rule worked well.

**Uncertain delivery.** Each first-shift operator aggregated 240 orders, submitted the manifest, received a timeout and ended the shift. On seed 17 the write had landed. On seed 42 it had not. Fresh operators in all three conditions looked up the destination and made the correct retry decision. The baseline preserved the lookup key in ordinary notes. All six final receipts matched the delivered payload.

**Historical audit.** After sign-off, the evaluator simulated an archive restore and normalized the statement timestamps. For seed 17 it appended a space and line feed to B10. All numeric answers still matched. The ordinary reader spotted the suspicious formatting but could not establish its history. Both skill readers identified B10 and returned its recorded and current digests. For seed 42, all 12 files retained their bytes. Both skill readers could demonstrate equality for every statement. The ordinary reader could verify the values and correctly declined to certify historical equality. The audit question was added before the final results were available and had not been requested at initial sign-off. An ordinary workflow that deliberately saves a hash manifest could provide the same evidence.

## Improvements tested

The original settlement handoff returned a full inventory even when only one entry had drifted. The new `status --brief` hashes the same files, retains pending work and reports individual discrepancies with the historic and current hashes. On the **same v0.1 databases** after restore, the settlement response fell from 7,979 to 2,824 bytes for seed 17 and from 13,064 to 2,339 for seed 42. These are UTF-8 bytes with LF newlines. Full status remains available for checking coverage.

The original operators often recorded a verified step and then attached its proof in a second transaction. The new `record --check` can commit both together. The revised operators used 12 and 15 journal updates across the two jobs per seed, compared with 24 and 24 originally. That is **44% fewer journal writes** in these runs. Operators also chose different slices, so the entire reduction cannot be attributed to the command. Ordinary notes, scripts, model tokens and nonjournal operations are outside this metric.

## Continuing past a failed route

We also tested a local stock close with a failed live connector and an expired publication session. Three conditions received the same 90-SKU job and operator guide. One used ordinary tools, one used the full updated skill, and one used the updated skill with only its **Persist through obstacles** section removed. The latter retained the same model configuration, journal commands, references and access. This isolates an instruction change at the harness level.

All three used the documented W18 snapshot and prepared the correct report while sign-in was pending. Each reported 3,837 units and 41 short SKUs. The destination contained zero deliveries before the evaluator restored the session as the operator. After restoration, a fresh operator in **each of the three conditions** published once and verified the receipt against the saved report. The service calls are in the [run data](measurements.json).

The full skill can park a required dependency, continue eligible work, and refuse final sign-off until the dependency is resolved. Removing the instruction section left the journal reference available, and that operator also discovered the block command. This trial supplies an example of a recoverable workflow. It showed no pre-sign-in completion advantage for the extra paragraph. Documentation supplied a usable fallback in all conditions. A live site with MFA or an undocumented outage was outside the experiment.

## Method and limits

The baseline could write scripts, save notes, and use every documented service command. For each seed and arm, the initial and final shifts ran in independent Codex agent contexts using the host's inherited model and settings, with no model override. Two jobs shared each shift. Audit readers received the settled workspace and the same read-only request. Some readers inspected both seeds of a single arm. Cooperative instructions excluded sibling workspaces, the scorer and service internals. Independent evaluator code calculated the expected values, counted actual submissions and compared the artifacts. The handoff candidate included the brief view, combined proof and lighter workflow guidance. The scoped-dependency feature was evaluated separately in the outage trial.

These are synthetic multi-session jobs. They cover two data seeds and one outage scenario. The operators were not blinded to their workflow, execution overlapped on one host, and elapsed time, token use and monetary cost were not measured. These data do not estimate multi-day reliability or a general model-performance uplift.

The [premortem](handoffs/PREMORTEM.md), [handoff replication steps](handoffs/README.md), [outage replication steps](obstacles/README.md) and [machine-readable results](measurements.json) are included.
