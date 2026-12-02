#!/usr/bin/env python3
"""Interrupt a local catalog delivery and recover it in a fresh process."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve()
JOURNAL = HERE.parents[1] / "skills/hyperistence/scripts/journal.py"
INTERRUPTED = 73
OUTPUT = "outbox/catalog-v1.json"


def journal(workspace, *arguments):
    call = subprocess.run(
        [sys.executable, str(JOURNAL), "--workspace", str(workspace), "--run", "catalog",
         *map(str, arguments)], check=True, text=True, stdout=subprocess.PIPE,
    )
    return json.loads(call.stdout)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def first_worker(workspace):
    initial = journal(workspace, "status")
    journal(workspace, "begin", "--rev", initial["revision"], "--action", "Deliver catalog v1",
            "--expect", "One index containing every supplied record, ordered by ID",
            "--key", "catalog-v1", "--lookup", OUTPUT)
    records = read_json(workspace / "records.json")
    with (workspace / OUTPUT).open("x", encoding="utf-8") as index:
        json.dump(sorted(records, key=lambda row: row["id"]), index, indent=2)
        index.flush()
        os.fsync(index.fileno())
    # The durable write succeeded. The coordinator never receives an acknowledgement.
    os._exit(INTERRUPTED)


def second_worker(workspace):
    handoff = journal(workspace, "status")
    pending = handoff["pending"]
    if not pending or pending["effect_key"] != "catalog-v1":
        raise RuntimeError("expected an unresolved catalog delivery")
    source = read_json(workspace / "records.json")
    destination = workspace / pending["lookup"]
    rows = read_json(destination)
    ids = [row["id"] for row in rows]
    if (ids != sorted(row["id"] for row in source)
            or {row["id"]: row["title"] for row in rows} !=
               {row["id"]: row["title"] for row in source}):
        raise RuntimeError("catalog does not match the source records")
    if list(destination.parent.iterdir()) != [destination]:
        raise RuntimeError("the outbox contains an unexpected extra artifact")
    saved = journal(workspace, "record", "--rev", handoff["revision"], "--effect", "confirmed",
                    "--observed", "Read the one existing delivery and compared IDs and titles",
                    "--next", "Attach source and delivery to the acceptance check")
    proof = journal(workspace, "prove", "--rev", saved["revision"], "--check", 1,
                    "--file", OUTPUT, "--file", "records.json", "--listing", "outbox",
                    "--observed", "All three source ID/title pairs appear once in ascending ID order")
    journal(workspace, "finish", "--rev", proof["revision"])


def demo():
    with tempfile.TemporaryDirectory(prefix="hyperistence-demo-") as folder:
        workspace = Path(folder)
        (workspace / "outbox").mkdir()
        records = [{"id": "M03", "title": "Cobalt cup"}, {"id": "M01", "title": "Reed basket"},
                   {"id": "M02", "title": "Sea chart"}]
        (workspace / "records.json").write_text(json.dumps(records), encoding="utf-8")
        journal(workspace, "init", "--goal", "Deliver a catalog index",
                "--scope", "Read the sample records and deliver one local index in outbox/",
                "--check", "Every source ID and title appears once, sorted by ID", "--limit", 1)
        writer = subprocess.run([sys.executable, str(HERE), "write", folder])
        if writer.returncode != INTERRUPTED:
            raise RuntimeError(f"expected the interruption point; worker returned {writer.returncode}")
        print("1. The first worker exited after writing the catalog and before recording success.")
        subprocess.run([sys.executable, str(HERE), "recover", folder], check=True)
        done = journal(workspace, "status")
        if done["state"] != "complete" or done["used"] != 1:
            raise RuntimeError("recovery failed to complete within the original allowance")
        print("2. A fresh worker verified all three records. One delivery, one reserved slice.")
        (workspace / OUTPUT).write_text("[]", encoding="utf-8")
        review = journal(workspace, "status")
        if review["state"] != "review" or review["checks"][0]["status"] != "changed":
            raise RuntimeError("the modified catalog should have invalidated the proof")
        print("3. Changing the finished catalog put the mission back into review.")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        demo()
    elif len(sys.argv) == 3 and sys.argv[1] in ("write", "recover"):
        worker = first_worker if sys.argv[1] == "write" else second_worker
        worker(Path(sys.argv[2]))
    else:
        raise SystemExit("Run: python examples/recovery_demo.py")
