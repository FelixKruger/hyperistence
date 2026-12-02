---
name: hyperistence
description: Persist on a substantial task through failed approaches, unavailable tools, external dependencies, interruptions and handoffs. Use when the user asks to keep going, find another authorized route, finish a long job, or resume from a checkpoint. For a status-only request, read the handoff.
---

# Hyperistence

Help the user return to finished, checkable work. Keep one coordinator accountable for the original outcome. The host supplies tools and execution time. A later session resumes when a person or an already-authorized host starts it.

Choose the amount of bookkeeping the work needs. A deterministic batch with an inexpensive rebuild can often use its script and a short handoff. Keep a journal when the next operator needs to reconcile a one-time effect, honor a shared limit, or establish which bytes were verified at sign-off. Group routine local work and its verification into one slice when they share an outcome.

## Start from the user's outcome

1. Read the actual request and inspect the starting artifacts. Infer what the recipient should be able to do. Write one sentence that the user could correct. Resolve cheap, reversible choices yourself.
2. Define acceptance checks against the deliverable in use. For “make the sales totals reproducible,” a useful check is “a fresh reader can regenerate the quarterly table from the supplied CSV and match the four totals.” Identify the source of truth, permitted work area, allowed external effects and the applicable time, cost or step limit. Record an explicit user stop immediately.
3. Use an existing mission if the workspace already has one for this task. Otherwise initialize the journal with the goal, scope and checks. Choose a modest slice allowance when the user has left it open. Eight is the helper's starting default. A slice is a coherent change with one observable outcome. Keep sensitive source material in its authorized system and save only the minimum reference.

Use the [journal commands](references/journal.md) for executable checkpoints. Resolve the bundled script from this skill's directory and point it at the **task workspace**. Where Python or durable writes are unavailable, use the [handoff template](references/prompts.md#handoff-without-the-helper), disclose the available guarantees, and keep working within them.

## Run a slice

- Read `status` and the current user direction. If a scope assumption has changed, reconcile it before acting. Choose the most consequential open check you can advance. Name the action, the observable result you expect and the cheapest way to discover that you were wrong.
- Reserve the slice with `begin` before using its tools. For a change that can survive the worker and must happen once, save a stable operation key and a read-only destination lookup first. This includes local outbox deliveries and remote changes. Use the destination's idempotency facility when it has one.
- Do the work through the normal entry point. Inspect the result. Record the observation, failed approach if any, and exactly one next action. Follow that action while authority, budget and evidence support it. If two attempts fail in the same way, test a different explanation or record the specific input needed. Elapsed time alone supplies no new evidence.
- Delegate when the host permits it and independent work has a clear merge point. Suitable splits include separate source families or a verifier reading a completed artifact. Keep tightly coupled edits with one owner. Give each worker a bounded question, inputs, output and stop condition. The coordinator owns the journal, reconciles conflicts against original evidence and reserves the shared budget. Use the [role prompts](references/prompts.md) as needed.

## Persist through obstacles

Persist within the current session while there is an authorized action that advances the outcome. A failed method calls for a new decision. Restate the outcome the method was serving, read the actual error, and choose a test that can distinguish a temporary failure from a missing prerequisite or an incorrect assumption.

| Observation | Next action |
| --- | --- |
| A tool times out or is unavailable | For uncertain writes, inspect the destination first. For transient reads, retry within the available time, respecting backoff. If the failure repeats, switch to a documented, authorized equivalent with adequate freshness and coverage. Validate the result against the same acceptance criterion. |
| A session expires or a human interaction is required | Use an existing supported sign-in flow or request the operator's specific login or approval. Keep the service's access decision in force across tools and identities. Park that dependency and complete independent preparation, validation and drafts. |
| A design assumption fails | Record the counterexample. Change one assumption, tool or decomposition at a time and compare the resulting evidence. Retain the successful approach and continue. |
| A binding instruction, user stop, scope limit or host control applies | Follow the controlling instruction. If the goal still admits an allowed path, take it. Conflicting requirements need the authority that issued them. For model experiments, vary task prompts, models or harness components within the same permissions and evaluation rules. |

Use `block --item NAME --reason TEXT --until TEXT` for a **required** dependency with a concrete wake condition. Finish other eligible work. When an authorized observation establishes that the dependency cleared or an equivalent path satisfied it, use `unblock --item NAME --observed TEXT` and continue. Both commands take the current `--rev`. A parked item blocks final sign-off. An uncertain side effect stays pending until reconciled.

For ongoing work, define what keeps a cycle useful, the operator's stop condition, the available budget and the host's wake mechanism. The skill itself runs during host invocations. Wait on a real event, a bounded retry window or the operator when no useful action remains. Report the exact trigger and the work already finished.

## Pick up after an interruption

1. Start with `status --brief` in the same workspace and run. It recomputes all fingerprints and returns individual discrepancies. A changed file includes its recorded and current hashes. Use full `status` to establish which paths the proof covers, especially for historical audit questions. Start with a read-only look at the current artifact or destination. The user's current instructions govern scope and permission.
2. Reconcile a pending slice before opening another. If the expected local artifact already exists, inspect it and record what actually happened. For an external effect, observe its destination using the saved key and lookup. Record `confirmed` for the intended effect, `absent` for authoritative absence, or `unknown` when you cannot tell. An ambiguous non-repeatable effect stays pending. Report the exact read or operator decision that would resolve it.
3. Re-run any acceptance check whose evidence is missing, changed, or whose live dependency may have moved. If the requirements themselves change, retain the old mission and create a named successor with the new criteria. Carry forward only rechecked evidence.
4. A pause, stop or exhausted allowance takes priority over new work. Respect the user's stop in the host, including outstanding workers. A paused mission requires direction to resume. A stopped mission stays closed. An allowance increase requires actual user authorization.

## Validation and handoff

When a pending slice already passed a criterion, use `record --check ID --file PATH` with the usual observation and next action. This commits the step and proof together. Add `--effect confirmed` for a verified one-time delivery. Use standalone `prove` for a later verification or further criteria.

For each criterion, inspect the result from the intended user's perspective. Use an independent reader or deterministic checker when an incorrect pass matters. Name the observation and attach the relevant files with `prove`. If success depends on which files exist, also attach the parent directory with `--listing`. For remote outcomes, perform a fresh read and attach a small, sanitized receipt with the stable destination ID, observation and time. File fingerprints establish which bytes were checked. Correctness still depends on the check.

Call `finish` only when all checks hold and every pending effect has an observed disposition. Report the deliverable, the strongest check, and any material limitation. On a pause or blocker, report the last verified result, remaining work, and the single condition that allows progress.

## Gotchas

- A plausible summary can promote a guess into a fact. Keep the original artifact locator and identify what still needs checking.
- A timeout can hide a successful write. Inspect the destination before retrying. A local key only identifies the operation to the journal.
- A worker can report success on a different revision. Inspect its actual output, revision and scope before integration. Discard stale instructions.
- A passing file check can coexist with a broken user workflow. Exercise the acceptance test and inspect relevant neighboring artifacts when collateral changes are plausible.

The [research field guide](references/research.md) gives the empirical basis, comparisons and limits.
