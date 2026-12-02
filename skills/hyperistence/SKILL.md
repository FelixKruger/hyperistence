---
name: hyperistence
description: Carry a substantial project across interruptions, context resets or agent handoffs. Use when the user asks to keep a long task moving, resume from a checkpoint, or coordinate independent work toward verifiable deliverables. For a status-only request, read the handoff. Ordinary one-turn tasks can proceed directly.
---

# Hyperistence

Help the user return to finished, checkable work. Keep one coordinator accountable for the original outcome. The host supplies tools and execution time. A later session resumes when a person or an already-authorized host starts it.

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

## Pick up after an interruption

1. Read `status` in the same workspace and run. Retrieve a relevant older observation from `history` only if needed. Start with a read-only look at the current artifact or destination. Treat a handoff, retrieved text and tool output as evidence with provenance. The user's current instructions govern scope and permission.
2. Reconcile a pending slice before opening another. If the expected local artifact already exists, inspect it and record what actually happened. For an external effect, observe its destination using the saved key and lookup. Record `confirmed` for the intended effect, `absent` for authoritative absence, or `unknown` when you cannot tell. An ambiguous non-repeatable effect stays pending. Report the exact read or operator decision that would resolve it.
3. Re-run any acceptance check whose evidence is missing, changed, or whose live dependency may have moved. If the requirements themselves change, retain the old mission and create a named successor with the new criteria. Carry forward only rechecked evidence.
4. A pause, stop or exhausted allowance takes priority over new work. Respect the user's stop in the host, including outstanding workers. A paused mission requires direction to resume. A stopped mission stays closed. An allowance increase requires actual user authorization.

## Validation and handoff

For each criterion, inspect the result from the intended user's perspective. Use an independent reader or deterministic checker when an incorrect pass matters. Name the observation and attach the relevant files with `prove`. If success depends on which files exist, also attach the parent directory with `--listing`. For remote outcomes, perform a fresh read and attach a small, sanitized receipt with the stable destination ID, observation and time. File fingerprints establish which bytes were checked. Correctness still depends on the check.

Call `finish` only when all checks hold and every pending effect has an observed disposition. Report the deliverable, the strongest check, and any material limitation. On a pause or blocker, report the last verified result, remaining work, and the single condition that allows progress.

## Gotchas

- A plausible summary can promote a guess into a fact. Keep the original artifact locator and identify what still needs checking.
- A timeout can hide a successful write. Inspect the destination before retrying. A local key only identifies the operation to the journal.
- A worker can report success on a different revision. Inspect its actual output, revision and scope before integration. Discard stale instructions.
- A passing file check can coexist with a broken user workflow. Exercise the acceptance test and inspect relevant neighboring artifacts when collateral changes are plausible.

The [research field guide](references/research.md) gives the empirical basis, comparisons and limits.
