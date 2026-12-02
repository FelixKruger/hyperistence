#!/usr/bin/env python3
"""Local checkpoint journal for Hyperistence. Python 3.10+, standard library."""

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


class JournalError(ValueError):
    """A rejected request leaves the previous checkpoint intact."""


def nonempty(value):
    value = value.strip()
    if not value:
        raise argparse.ArgumentTypeError("supply non-empty text")
    return value


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("use a positive integer")
    return number


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workspace", type=Path, default=Path.cwd(),
                     help="existing project directory (default: current directory)")
    cli.add_argument("--run", default="default", help="mission name within the workspace")
    sub = cli.add_subparsers(dest="command", required=True)
    start = sub.add_parser("init", help="create a mission with fixed acceptance checks")
    start.add_argument("--goal", required=True, type=nonempty)
    start.add_argument("--scope", required=True, type=nonempty)
    start.add_argument("--check", action="append", required=True, type=nonempty)
    start.add_argument("--limit", type=positive, default=8, help="maximum work slices")
    status = sub.add_parser("status", help="read the current handoff and recompute file fingerprints")
    status.add_argument("--brief", action="store_true", help="show evidence counts and individual discrepancies")
    sub.add_parser("history", help="read the ordered history of accepted journal operations")

    def mutation(name, help_text):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("--rev", required=True, type=positive,
                             help="revision observed by this coordinator")
        return command

    begin = mutation("begin", "reserve one slice before starting work")
    begin.add_argument("--action", required=True, type=nonempty)
    begin.add_argument("--expect", required=True, type=nonempty)
    begin.add_argument("--key", type=nonempty, help="stable identity for one external effect")
    begin.add_argument("--lookup", type=nonempty, help="read-only way to inspect its destination")
    record = mutation("record", "save what happened in the pending slice")
    record.add_argument("--observed", required=True, type=nonempty)
    record.add_argument("--next", required=True, type=nonempty)
    record.add_argument("--effect", choices=("confirmed", "absent", "unknown"))
    prove = mutation("prove", "attach checked local evidence to one acceptance criterion")
    prove.add_argument("--observed", required=True, type=nonempty)
    for action in (record, prove):
        action.add_argument("--check", required=action is prove, type=positive)
        action.add_argument("--file", action="append", default=[], help="workspace-relative evidence file")
        action.add_argument("--listing", action="append", default=[],
                            help="track names and entry types directly inside a workspace directory")
    mutation("finish", "complete a mission with current proof for every criterion")
    block = mutation("block", "park one required dependency while independent work continues")
    block.add_argument("--item", required=True, type=nonempty)
    block.add_argument("--reason", required=True, type=nonempty)
    block.add_argument("--until", required=True, type=nonempty, help="observable condition for resuming")
    clear = mutation("unblock", "record the observation that resolves one required dependency")
    clear.add_argument("--item", required=True, type=nonempty)
    clear.add_argument("--observed", required=True, type=nonempty)
    for name in ("pause", "resume", "stop", "extend"):
        command = mutation(name, {"pause": "hold all new work", "resume": "resume a pause or review",
                                  "stop": "permanently stop this mission",
                                  "extend": "record an explicitly authorized higher limit"}[name])
        command.add_argument("--reason", required=True, type=nonempty)
        if name == "extend":
            command.add_argument("--limit", required=True, type=positive)
    return cli


def database_path(root, name, create):
    if not root.is_dir():
        raise JournalError("select an existing workspace directory")
    if (not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", name)
            or re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", name)):
        raise JournalError("use 1–48 lowercase letters, digits or hyphens for the run name")
    folder = root / ".hyperistence"
    path = folder / (name + ".sqlite3")
    if folder.resolve() != folder or path.resolve() != path:
        raise JournalError("the journal must stay directly inside the workspace")
    if create:
        folder.mkdir(mode=0o700, exist_ok=True)
        try:
            with (folder / ".gitignore").open("x", encoding="utf-8") as ignore:
                ignore.write("*\n")
        except FileExistsError:
            pass
    elif not path.is_file():
        raise JournalError("no journal for this workspace and run; use init to create it")
    return path


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def initialize(db, args):
    if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
        raise JournalError("this journal already exists; use status or choose another --run")
    if len(set(args.check)) != len(args.check):
        raise JournalError("each acceptance criterion must be distinct")
    for statement in (
        """CREATE TABLE mission (goal TEXT, scope TEXT, step_limit INTEGER,
                                 state TEXT, reason TEXT, revision INTEGER)""",
        """CREATE TABLE checks (id INTEGER PRIMARY KEY, criterion TEXT,
                                observed TEXT, files TEXT)""",
        """CREATE TABLE steps (id INTEGER PRIMARY KEY, action TEXT, expect TEXT,
                               effect_key TEXT, lookup TEXT, outcome TEXT,
                               observed TEXT, next TEXT)""",
        "CREATE UNIQUE INDEX one_pending ON steps(outcome) WHERE outcome = 'pending'",
        """CREATE TABLE events (revision INTEGER PRIMARY KEY, utc TEXT,
                                operation TEXT, details TEXT)""",
    ):
        db.execute(statement)
    db.execute("PRAGMA user_version=1")
    db.execute("INSERT INTO mission VALUES (?, ?, ?, 'active', '', 1)",
               (args.goal, args.scope, args.limit))
    db.executemany("INSERT INTO checks(criterion) VALUES (?)", [(c,) for c in args.check])
    return {"checks": len(args.check), "limit": args.limit}


def fingerprint(root, name, kind="file"):
    relative = Path(name)
    if not name.strip() or relative.anchor or ".." in relative.parts:
        raise JournalError("evidence must be a relative path inside the workspace")
    path = (root / relative).resolve()
    if (not path.is_relative_to(root) or path.is_relative_to(root / ".hyperistence")
            or (root / relative).is_relative_to(root / ".hyperistence")):
        raise JournalError("evidence must be a project artifact outside the journal directory")
    if not path.exists():
        raise FileNotFoundError(relative.as_posix())
    if kind == "listing":
        if not path.is_dir():
            raise JournalError("a listing requires a directory")
        entries = []
        for item in path.iterdir():
            if item.is_symlink():
                entry_type = "link"
            elif item.is_dir():
                entry_type = "directory"
            elif item.is_file():
                entry_type = "file"
            else:
                entry_type = "other"
            entries.append((item.name, entry_type))
        payload = json.dumps(sorted(entries), ensure_ascii=True, separators=(",", ":")).encode("ascii")
        return {"path": relative.as_posix(), "kind": "listing", "entries": len(entries),
                "sha256": hashlib.sha256(payload).hexdigest()}
    if not path.is_file():
        raise JournalError("evidence must be a regular file")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return {"path": relative.as_posix(), "sha256": digest.hexdigest(), "bytes": size}


def assess_checks(db, root):
    checks = []
    for row in db.execute("SELECT * FROM checks ORDER BY id"):
        files = json.loads(row["files"] or "[]")
        for item in files:
            try:
                seen = fingerprint(root, item["path"], item.get("kind", "file"))
                item["status"] = "current" if seen["sha256"] == item["sha256"] else "changed"
                if item["status"] == "changed":
                    item["current_sha256"] = seen["sha256"]
            except FileNotFoundError:
                item["status"] = "missing"
            except (OSError, RuntimeError, JournalError):
                item["status"] = "unreadable"
        issue = next((f["status"] for f in files if f["status"] != "current"), None)
        checks.append({"id": row["id"], "criterion": row["criterion"],
                       "status": issue or ("current" if files else "unverified"),
                       "observed": row["observed"], "files": files})
    return checks


def pending_step(db):
    row = db.execute("SELECT * FROM steps WHERE outcome='pending'").fetchone()
    return dict(row) if row else None


def used_steps(db):
    return db.execute("SELECT COUNT(*) FROM steps").fetchone()[0]


def open_dependencies(db):
    remaining = {}
    for row in db.execute("SELECT operation, details FROM events WHERE operation IN ('block','unblock') "
                          "ORDER BY revision"):
        detail = json.loads(row["details"])
        if row["operation"] == "block":
            remaining[detail["item"]] = detail
        else:
            remaining.pop(detail["item"], None)
    return remaining


def handoff(db, mission, root):
    checks = assess_checks(db, root)
    state = mission["state"]
    if state == "complete" and any(c["status"] != "current" for c in checks):
        state = "review"
    recent = db.execute("SELECT * FROM steps WHERE outcome <> 'pending' ORDER BY id DESC LIMIT 3")
    return {"goal": mission["goal"], "scope": mission["scope"], "revision": mission["revision"],
            "state": state, "reason": mission["reason"], "used": used_steps(db),
            "limit": mission["step_limit"], "pending": pending_step(db),
            "checks": checks, "recent": [dict(row) for row in recent],
            "blocked_items": list(open_dependencies(db).values())}


def attach_proof(db, root, args):
    if not db.execute("SELECT 1 FROM checks WHERE id=?", (args.check,)).fetchone():
        raise JournalError("unknown criterion")
    if not args.file and not args.listing:
        raise JournalError("attach at least one --file or --listing to the observation")
    files = [fingerprint(root, name) for name in dict.fromkeys(args.file)]
    files.extend(fingerprint(root, name, "listing") for name in dict.fromkeys(args.listing))
    db.execute("UPDATE checks SET observed=?, files=? WHERE id=?",
               (args.observed, json.dumps(files), args.check))
    return {"check": args.check, "observed": args.observed, "files": files}


def begin_step(db, mission, args):
    if pending_step(db):
        raise JournalError("inspect and reconcile the pending slice before beginning another")
    if used_steps(db) >= mission["step_limit"]:
        raise JournalError("slice limit reached; record existing evidence or report the boundary")
    if bool(args.key) != bool(args.lookup):
        raise JournalError("an external effect needs both --key and --lookup")
    if args.key:
        for old in db.execute("SELECT lookup, outcome FROM steps WHERE effect_key=?", (args.key,)):
            if old["outcome"] == "confirmed":
                raise JournalError("that effect key already has a confirmed receipt")
            if old["lookup"] != args.lookup:
                raise JournalError("the stable effect key is bound to another lookup")
    cursor = db.execute("""INSERT INTO steps(action, expect, effect_key, lookup, outcome)
                           VALUES (?, ?, ?, ?, 'pending')""",
                        (args.action, args.expect, args.key, args.lookup))
    return {"step": cursor.lastrowid, "action": args.action, "expect": args.expect,
            "key": args.key, "lookup": args.lookup}


def record_step(db, args):
    pending = pending_step(db)
    if not pending:
        raise JournalError("there is no pending slice")
    if bool(pending["effect_key"]) != bool(args.effect):
        raise JournalError("give --effect only for a slice that has a recorded effect key; "
                           "such a slice requires an explicit destination observation")
    outcome = {"unknown": "pending", None: "recorded"}.get(args.effect, args.effect)
    db.execute("UPDATE steps SET outcome=?, observed=?, next=? WHERE id=?",
               (outcome, args.observed, args.next, pending["id"]))
    return {"step": pending["id"], "effect": args.effect, "observed": args.observed,
            "next": args.next, "pending": outcome == "pending"}


def update_mission(db, mission, root, args):
    command = args.command
    state = mission["state"]
    if args.rev != mission["revision"]:
        raise JournalError(f"stale revision {args.rev}; reread status (current {mission['revision']})")
    if state == "stopped":
        raise JournalError("this mission was stopped; its history is read-only")
    if command == "resume":
        if state != "paused" and handoff(db, mission, root)["state"] != "review":
            raise JournalError("resume requires a paused mission or changed completion evidence")
        db.execute("UPDATE mission SET state='active', reason=?", (args.reason,))
        return {"reason": args.reason}
    if state == "complete":
        raise JournalError("mission already complete; inspect status for evidence drift")
    if command in ("stop", "pause"):
        db.execute("UPDATE mission SET state=?, reason=?",
                   ("stopped" if command == "stop" else "paused", args.reason))
        return {"reason": args.reason}
    if command == "extend":
        if args.limit <= mission["step_limit"]:
            raise JournalError("an extension must raise the existing limit")
        db.execute("UPDATE mission SET step_limit=?", (args.limit,))
        return {"previous_limit": mission["step_limit"], "limit": args.limit, "reason": args.reason}
    if state != "active":
        raise JournalError("mission is paused; await the operator's direction")
    if command in ("block", "unblock"):
        blocked = open_dependencies(db)
        if command == "unblock":
            if args.item not in blocked:
                raise JournalError("no open dependency with that item name")
            return {"item": args.item, "observed": args.observed}
        if args.item in blocked:
            raise JournalError("dependency already parked; inspect its wake condition")
        return {"item": args.item, "reason": args.reason, "until": args.until}
    if command == "begin":
        return begin_step(db, mission, args)
    if command == "record":
        if not args.check and (args.file or args.listing):
            raise JournalError("identify the verified criterion with --check")
        if args.check and args.effect in ("unknown", "absent"):
            raise JournalError("resolve this effect before attaching completion evidence")
        result = record_step(db, args)
        if args.check:
            result.update(attach_proof(db, root, args))
        return result
    if pending_step(db):
        raise JournalError("record the pending slice before proving or finishing")
    if command == "prove":
        return attach_proof(db, root, args)
    if open_dependencies(db):
        raise JournalError("required dependencies remain open; inspect blocked_items in status")
    gaps = [str(c["id"]) for c in assess_checks(db, root) if c["status"] != "current"]
    if gaps:
        raise JournalError("inspect and verify criteria " + ", ".join(gaps))
    db.execute("UPDATE mission SET state='complete', reason=''")
    return {"checks_current": db.execute("SELECT COUNT(*) FROM checks").fetchone()[0]}


def run(args):
    root = args.workspace.resolve()
    create = args.command == "init"
    path = database_path(root, args.run, create)
    mode = "rwc" if create else "rw"
    with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True,
                                 isolation_level=None, timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        read_only = args.command in ("status", "history")
        db.execute("BEGIN" if read_only else "BEGIN IMMEDIATE")
        if create:
            details = initialize(db, args)
            revision = 1
        else:
            if db.execute("PRAGMA user_version").fetchone()[0] != 1:
                raise JournalError("unrecognized journal format")
            mission = db.execute("SELECT * FROM mission").fetchone()
            if args.command == "status":
                result = handoff(db, mission, root)
                if args.brief:
                    for check in result["checks"]:
                        files = check.pop("files")
                        check["evidence_count"] = len(files)
                        check["discrepancies"] = [f for f in files if f["status"] != "current"]
                return result
            if args.command == "history":
                return [{"revision": row["revision"], "utc": row["utc"], "operation": row["operation"],
                         "details": json.loads(row["details"])}
                        for row in db.execute("SELECT * FROM events ORDER BY revision")]
            details = update_mission(db, mission, root, args)
            revision = mission["revision"] + 1
            db.execute("UPDATE mission SET revision=?", (revision,))
        db.execute("INSERT INTO events VALUES (?, ?, ?, ?)",
                   (revision, stamp(), args.command, json.dumps(details)))
        return {"revision": revision, "state": db.execute("SELECT state FROM mission").fetchone()[0],
                "operation": args.command, **details}


def main():
    try:
        result = run(parser().parse_args())
    except (JournalError, OSError, RuntimeError, sqlite3.Error) as error:
        print(f"hyperistence: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
