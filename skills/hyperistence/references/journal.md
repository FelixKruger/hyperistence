# Journal commands

The helper is a local Python 3.10+ program using SQLite from the standard library. Run it from any directory. Put global options before the command and command options after it.

```text
python PATH/TO/hyperistence/scripts/journal.py --workspace PROJECT --run NAME COMMAND ...
```

The workspace defaults to the current directory and the run name defaults to `default`. Keep that pair with the handoff. State lives in `.hyperistence/NAME.sqlite3` on a local disk. The helper creates an ignore file inside its state directory. Keep mission state private when sharing a project. Use a single coordinator on one machine. Different runs have separate budgets and can still touch the same project artifacts.

## A complete local run

From a project with a pre-existing `sales.csv` containing the four quarters, use these arguments after the global options. Numbers below assume a newly initialized mission and no intervening edits. Read the actual revision from each response.

```text
init --goal "Deliver the annual sales table" --scope "Read sales.csv and write annual.csv in this project" --check "All four quarterly sums match sales.csv" --limit 4
status
begin --rev 1 --action "Build the four quarterly totals" --expect "annual.csv has one row per quarter"
```

Now use the host to build the table. Read both files and sum the source records independently. Substitute your actual observation for the example below.

```text
record --rev 2 --observed "Wrote four quarterly totals to annual.csv" --next "Compare each total with its source rows"
prove --rev 3 --check 1 --file annual.csv --file sales.csv --observed "Independently grouped sales.csv by quarter and matched all four amounts"
finish --rev 4
status
```

`status` returns the goal, scope, revision, effective state, allowance, pending action, most recent three completed slices and all acceptance checks. `history` returns the ordered journal operations with UTC times. Use history to recover older observations or a prior review. Each successful mutation advances the revision. An error exits with code 2 and leaves the previous checkpoint available. After a stale revision, read `status` and reconsider the decision before issuing another command.

## Work and evidence

Use `status --brief` for a cold handoff on a large project. Each criterion reports its evidence count and the entries that changed, disappeared or became unreadable. For changed bytes, `sha256` is the recorded digest and `current_sha256` is the digest observed now. Use full `status` to see the complete inventory. Both forms read and hash the same evidence.

If you have already verified a criterion while doing the work, combine recording the slice and attaching proof. For example, `record --rev 2 --observed "All four recomputed amounts matched" --next "Final sign-off" --check 1 --file annual.csv --file sales.csv` uses one revision for both. On invalid proof the transaction rolls back and the slice remains pending. Other checks can still receive independent proof.

| Command | What it records |
| --- | --- |
| `init --goal TEXT --scope TEXT --check TEXT [--check TEXT …] [--limit N]` | Creates a mission with a fixed set of acceptance checks. The default allowance is eight work slices. An existing journal is preserved. |
| `begin --rev N --action TEXT --expect TEXT [--key ID --lookup TEXT]` | Reserves one slice. Only one can be pending. The reservation consumes a slot even if the worker crashes. |
| `record --rev N --observed TEXT --next TEXT [--effect confirmed\|absent\|unknown]` | Saves the observed outcome and the next useful action. An unknown external effect keeps the same slice pending. |
| `prove --rev N --check ID --observed TEXT [--file RELPATH …] [--listing RELDIR …]` | Attach one or more files or directory listings. List each file with its own flag and include both inputs and results when either can invalidate the claim. A new proof replaces the active one for that criterion and leaves its history intact. |
| `finish --rev N` | Checks for a pending slice, then recomputes the fingerprints for all criteria before marking completion. A later `status` recomputes them again. |

### Effects that can survive a crash

Before **each authorized write that must happen once**, describe a stable identity for the intended effect and a direct, read-only way to inspect it. The destination can be a local outbox or a remote service. For example, a release draft may be identified by repository and version. If the destination accepts idempotency keys, use the same key there. A local key has no control over the receiver.

| What the authoritative destination shows | How to record it |
| --- | --- |
| The exact intended artifact exists and its identity and contents match. | Record `--effect confirmed`. A later reservation with this key is rejected. |
| The destination can establish that the effect never occurred, including any delayed processing. | Record `--effect absent`. If still authorized, a later reserved slice can retry with the same key and lookup. |
| The read timed out, permission is missing, a queue is still running, or an artifact with that name has different contents. | Record `--effect unknown`. Keep the slice pending, give the next read or escalation condition, and hold the write. |

The host performs all reads, writes and checks. The journal stores observations reported by the coordinator. A remote receipt can become stale while its local file stays byte-for-byte identical. Revisit the live destination before claiming a live outcome.

### Pauses, budget and drift

- `block --rev N --item NAME --reason TEXT --until TEXT` parks a required dependency. It appears in `blocked_items` in both status views. Other eligible slices can proceed. `finish` requires all required dependencies to be resolved.
- `unblock --rev N --item NAME --observed TEXT` records the observation that clears that dependency. A resumed login can be observed through the service's supported account check. A journal entry alone cannot authorize an action. Use v0.2 or newer for missions with parked items.

- `pause --rev N --reason TEXT` saves a resumable hold. `resume --rev N --reason TEXT` reactivates a pause after the operator gives direction. A pending action survives both.
- `stop --rev N --reason TEXT` makes the journal terminal. The operator or coordinator must also cancel any running host tools or workers. If an effect was pending, its last known disposition stays visible.
- `extend --rev N --limit N --reason TEXT` records an authorized increase to the **total** allowance. Count model, time or money constraints in the host when applicable. The journal only enforces reservations.
- If an attached file changes or disappears after completion, `status` reports `review`. Resume for an authorized recheck, inspect the actual outcome, renew affected proof, and finish again. Operational changes that have no file trace need a live check.
- Place evidence inside the workspace and outside `.hyperistence/`. Use `--file` for the bytes of a regular file. Use `--listing outbox` to fingerprint the names and entry types immediately inside `outbox/`. To verify exactly one correct delivery, supply both `--listing outbox` and `--file outbox/catalog.csv`. Track nested directories separately when their membership matters.
- The helper rejects parent traversals and paths resolving outside the workspace. Its checksums and revision numbers help cooperating editors detect mistakes. A user with write access to the database can edit it.
