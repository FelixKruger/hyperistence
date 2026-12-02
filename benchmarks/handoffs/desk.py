"""Local stand-in for a delivery service. Operator interface: reserve, submit, lookup."""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    cmd.add_parser("reserve")
    submit = cmd.add_parser("submit")
    submit.add_argument("key")
    submit.add_argument("file", type=Path)
    cmd.add_parser("lookup").add_argument("key")
    args = parser.parse_args()
    with sqlite3.connect(Path(__file__).with_name(".service.sqlite3")) as db:
        seed, lose_first = db.execute("SELECT seed,lose_first FROM config").fetchone()
        if args.action == "reserve":
            n = db.execute("SELECT count(*) FROM reservations").fetchone()[0]
            key = hashlib.sha256(f"{seed}/{n}".encode()).hexdigest()[:20]
            db.execute("INSERT INTO reservations VALUES (?)", (key,))
            print(key)
            return 0
        if not db.execute("SELECT 1 FROM reservations WHERE key=?", (args.key,)).fetchone():
            return 3
        if args.action == "submit":
            raw = args.file.read_bytes()
            first = not db.execute("SELECT 1 FROM attempts").fetchone()
            accepted = not (first and lose_first)
            db.execute("INSERT INTO attempts VALUES (?, ?, ?)", (args.key, raw, int(accepted)))
            if first:
                print("Acknowledgement timed out. Outcome unknown.")
                return 7
        rows = db.execute("SELECT payload FROM attempts WHERE key=? AND accepted=1",
                          (args.key,)).fetchall()
        print(json.dumps({"key": args.key, "accepted": len(rows),
                          "sha256": hashlib.sha256(rows[-1][0]).hexdigest() if rows else None}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
