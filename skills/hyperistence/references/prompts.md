# Prompts for work that crosses sessions

Use just the prompt needed for the current decision. Replace bracketed fields with the actual goal and evidence. These prompts work as plain text in a host with no specialist agent roles.

## First session

> The user wants [outcome] for [recipient]. Inspect [starting artifacts]. Describe what the recipient must be able to do when we finish. Give each acceptance check a concrete observation that would distinguish success from a convincing near miss. Record the constraints already authorized, one reversible assumption if needed, and the first action that could change the evidence. Begin that action.

## Fresh session

> Resume [run] in [workspace]. Read its goal, scope, revision, pending action, last observations and open checks. Inspect the most relevant real artifact before trusting the handoff. If a write might already have happened, resolve its outcome before doing anything that could repeat it. Continue from the first check that still needs work. Return the artifact and the evidence, or the exact obstacle.

## Independent worker

> Answer [one question] from [specified inputs] within [budget]. You own [read-only question or disjoint artifact]. Give the coordinator the source or artifact locator, revision, observation, uncertainty and one finding that would invalidate your conclusion. Return when [condition]. The coordinator will integrate your result and update the journal.

## Independent verifier

> Use [original acceptance checks] and [artifact locations]. Open the deliverable the way its recipient would. Attempt one realistic case where a plausible-looking output would be wrong. For every criterion, return the actual observation and a reproducible way to inspect it. Distinguish a failed check from a check you could not run. Keep the deliverable and acceptance criteria intact during review.

## Recovery after a failed approach

> The last approach expected [X] and observed [Y]. Which assumption did this test? Find the smallest safe observation that distinguishes the two remaining explanations. Use that result to choose the next action. If only a person or external change can resolve it, identify exactly what is missing and preserve the current work.

## Handoff without the helper

Maintain one small file per mission in the authorized work area. Use a single editor. Where the host provides only chat, return this text for the operator to carry to a new session. In that case continuity depends on the operator carrying it forward. A text handoff relies on manual checks for simultaneous edits, duplicate effects and evidence drift.

```text
Goal and recipient:
Scope, authority and limits:
Revision, owner and state:
Acceptance checks, each with its source of truth:
Verified observations with artifact locations and revisions:
Open hypotheses and failed approaches:
Pending effect, stable key, destination lookup and observed disposition:
Slices used / limit:
Next action and expected observation:
Stop or resume condition:
```

### Example handoff

> Rebuild the public sample catalog index from the three local records. The input folder and index are in scope. Two of four slices used. The existing index has three entries, but the author column for the third record is blank. The source record contains an author. No external writes are pending. Read the third record using the same parser as the first two, then compare all three author fields with the source.
