# Hyperistence

Give an AI agent a project and have it keep working when a method fails. Hyperistence is a portable Agent Skill for choosing another authorized approach, finishing independent work behind a blocked dependency, and picking up a verifiable handoff in a fresh session.

Suppose your agent writes a catalog export and the session dies before it reports success. The next agent can read what was intended, find the existing export, compare it with the source, and finish without sending it twice. If someone later edits a file used as proof, Hyperistence flags the affected check for review.

## Try it in under a minute

With Python 3.10 or later, run the offline demonstration from a clone or an extracted copy of this repository.

```sh
git clone https://github.com/FelixKruger/hyperistence.git
cd hyperistence
python examples/recovery_demo.py
```

The demo runs two workers in separate processes in a temporary directory, interrupts the first immediately after a file write, and verifies the recovered index. The last line shows what happens when the verified file changes. Models, credentials and network access are unnecessary for the demo.

## Install the skill

Download the release ZIP and extract its `hyperistence` folder into your host's skills directory. The ZIP includes the prompts, research guide, journal and license. [Download Hyperistence v0.2.0](https://github.com/FelixKruger/hyperistence/releases/download/v0.2.0/Hyperistence-v0.2.0.zip)

To install from a source checkout, copy the entire [hyperistence skill folder](skills/hyperistence/). Run one of these examples from the root of the repository.

**Codex on macOS or Linux**

```sh
mkdir -p ~/.agents/skills
cp -R skills/hyperistence ~/.agents/skills/
```

**Codex on Windows PowerShell**

```powershell
$skillsDir = Join-Path $env:USERPROFILE '.agents\skills'
New-Item -ItemType Directory -Force -Path $skillsDir | Out-Null
Copy-Item -Recurse -LiteralPath '.\skills\hyperistence' -Destination $skillsDir
```

For project-only installation, copy the folder to `.agents/skills/hyperistence/` inside the project. Claude Code uses `.claude/skills/hyperistence/` inside a project or `~/.claude/skills/hyperistence/` for personal use. Open a new session and invoke `$hyperistence` in Codex or `/hyperistence` in Claude Code. Other clients can use the same skill directory or load its instructions explicitly. [Codex skill locations](https://developers.openai.com/codex/skills/) · [Claude Code skill locations](https://code.claude.com/docs/en/skills)

**Give it a real job**

> Use Hyperistence to reconcile the two catalog files in this project. Deliver one entry per stable ID and a short list of conflicting titles for my review. Keep both originals intact. Work locally. If we start a new session, continue from the last verified result.

In a new session, say **“Use Hyperistence to resume the catalog reconciliation in this workspace.”** The next worker reads the current handoff and inspects the actual files. For a read-only update, ask **“Show the Hyperistence status for the catalog. Hold further work.”**

## How it works

| What the agent needs to know | What Hyperistence keeps |
| --- | --- |
| What would count as done? | The user's goal, allowed scope and fixed acceptance checks. |
| What if a session dies mid-step? | The action reserved before work began, its expected outcome, and a destination lookup for external effects. |
| What can a new worker trust? | Observations, artifact paths, fingerprints of files and directory listings, the latest unfinished step, and the next useful action. |
| Would another worker help? | A coordinator can delegate independent questions with a shared budget and explicit return criteria. |
| When should work stop? | A slice limit, resumable pause, terminal stop and completion check. The host supplies any scheduling and enforces its own tool permissions. |

The optional journal runs on the Python standard library. It stores a SQLite file under `.hyperistence/` in the task workspace. Revisions protect cooperating coordinators from committing a stale update. Read-only destination checks help resolve uncertain external effects. Fingerprints identify the files a verifier examined. A person or a task-specific check supplies the judgment about correctness.

## Read or adapt

- [Skill instructions](skills/hyperistence/SKILL.md) cover starting, delegating, resuming and verifying work.
- [Matched trial results](benchmarks/RESULTS.md) compare ordinary agents and two versions of the skill on multi-session work, including a historical audit and an outage with an expired sign-in.
- [Reusable prompts](skills/hyperistence/references/prompts.md) cover the first session, a fresh worker, an independent verifier, and recovery after a failed approach. There is also a plain-text handoff for hosts without Python.
- [Journal reference](skills/hyperistence/references/journal.md) walks through a complete mission and the decisions after an uncertain write.
- [Research field guide](skills/hyperistence/references/research.md) traces the HPMA idea to its source, reviews 21 publications and gives a reproducible plan for comparing Hyperistence with a simpler workflow.

Run the behavioral tests with `python -m unittest discover -s tests -v`. They cover interruption, effect reconciliation, evidence drift, budgets, cancellation, simultaneous revisions and isolated runs. The tests and demo exercise recovery semantics. Comparative performance on your team's tasks is an empirical question.

Released under the [MIT License](LICENSE).
