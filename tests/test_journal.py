"""Exercise the journal through the same command line used by the skill."""

import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor


SCRIPT = Path(__file__).resolve().parents[1] / "skills/hyperistence/scripts/journal.py"


class JournalTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.workspace = self.scratch / "report project"
        self.workspace.mkdir()

    def invoke(self, *args, run="report"):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--workspace", str(self.workspace), "--run", run, *args],
            cwd=self.scratch,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def call(self, *args, run="report", ok=True):
        result = self.invoke(*args, run=run)
        details = f"{args!r}: exit {result.returncode}\n{result.stdout}\n{result.stderr}"
        if ok:
            self.assertEqual(result.returncode, 0, details)
        else:
            self.assertNotEqual(result.returncode, 0, details)
        return result

    def init(self, *checks, limit=4, run="report"):
        args = ["init", "--goal", "Deliver the inventory report", "--scope", "Local report files"]
        for check in checks or ("The report records four items",):
            args.extend(["--check", check])
        self.call(*args, "--limit", str(limit), run=run)

    def status(self, run="report"):
        return json.loads(self.call("status", run=run).stdout)

    def mutate(self, command, *args, ok=True, run="report"):
        revision = self.status(run)["revision"]
        return self.call(command, "--rev", str(revision), *args, ok=ok, run=run)

    def start_step(self, **kwargs):
        self.mutate("begin", "--action", "Count inventory", "--expect", "Four items", **kwargs)

    def record_count(self):
        self.mutate("record", "--observed", "Counted four items", "--next", "Verify the report")

    def test_interrupted_step_recovers_in_a_fresh_process(self):
        self.init()
        self.start_step()
        (self.workspace / "report.txt").write_text("Items: 4\n", encoding="utf-8")

        # A new caller has only the workspace. The step has consumed its budget slot.
        recovered = self.status()
        self.assertIsInstance(recovered["pending"], dict)
        self.assertIn("Count inventory", json.dumps(recovered["pending"]))
        self.assertEqual(recovered["used"], 1)
        self.start_step(ok=False)
        self.assertEqual(recovered["pending"], self.status()["pending"])

        self.record_count()
        self.mutate("finish", ok=False)
        check = self.status()["checks"][0]["id"]
        self.mutate("prove", "--check", str(check), "--file", "report.txt", "--observed", "Read four items")
        self.mutate("finish")
        final = self.status()
        self.assertEqual(final["state"], "complete")
        self.assertEqual(final["used"], 1)
        self.assertIsNone(final["pending"])

    def test_uncertain_delivery_requires_observation_and_confirmed_key_cannot_repeat(self):
        self.init()
        begin = ("begin", "--action", "Deliver review copy", "--expect", "One receipt",
                 "--key", "review-copy-1", "--lookup", "Read receipts.txt for review-copy-1")
        self.mutate(*begin)
        receipt = self.workspace / "receipts.txt"
        receipt.write_text("review-copy-1\n", encoding="utf-8")

        # Delivery succeeded but the process exited before it acknowledged the write.
        self.mutate("record", "--effect", "unknown", "--observed", "Lost acknowledgement",
                    "--next", "Inspect receipts.txt")
        self.assertIsInstance(self.status()["pending"], dict)
        self.mutate(*begin, ok=False)
        self.mutate("finish", ok=False)

        observed = receipt.read_text(encoding="utf-8").splitlines()
        self.assertEqual(observed, ["review-copy-1"])
        self.mutate("record", "--effect", "confirmed", "--observed", "One receipt for review-copy-1",
                    "--next", "Verify the report")
        self.assertIsNone(self.status()["pending"])
        self.mutate(*begin, ok=False)
        self.assertEqual(self.status()["used"], 1)

    def test_budget_is_charged_at_begin_and_persists_until_explicit_extension(self):
        self.init(limit=1)
        self.start_step()
        self.assertEqual(self.status()["used"], 1)
        self.record_count()
        self.start_step(ok=False)
        self.assertEqual(self.status()["limit"], 1)
        self.mutate("extend", "--limit", "2", "--reason", "Owner authorized one additional step")
        self.start_step()
        final = self.status()
        self.assertEqual((final["used"], final["limit"]), (2, 2))

    def test_confirmed_absence_releases_the_pending_step(self):
        self.init()
        self.mutate("begin", "--action", "Save a review copy", "--expect", "A copy exists",
                    "--key", "copy-2", "--lookup", "Read review-copy.txt")
        copy = self.workspace / "review-copy.txt"
        self.assertFalse(copy.exists())
        self.mutate("record", "--effect", "absent", "--observed", "Review copy is absent",
                    "--next", "Recheck the source inventory")
        after = self.status()
        self.assertIsNone(after["pending"])
        self.assertEqual(after["used"], 1)
        self.start_step()

    def test_stopped_pending_run_remains_stopped_after_restart(self):
        self.init()
        self.start_step()
        pending = self.status()["pending"]
        self.mutate("stop", "--reason", "Owner cancelled the report")
        self.mutate("resume", "--reason", "Reopened the directory", ok=False)
        self.mutate("record", "--observed", "Should stay cancelled", "--next", "None", ok=False)
        self.start_step(ok=False)
        stopped = self.status()
        self.assertEqual(stopped["state"], "stopped")
        self.assertEqual(stopped["pending"], pending)
        self.assertEqual(stopped["used"], 1)

    def test_paused_run_rejects_work_until_explicit_resume(self):
        self.init()
        self.mutate("pause", "--reason", "Waiting for the revised inventory")
        self.start_step(ok=False)
        self.assertEqual(self.status()["state"], "paused")
        self.mutate("resume", "--reason", "Owner supplied the revised inventory")
        self.start_step()
        self.assertEqual(self.status()["state"], "active")

    def test_change_before_finish_and_missing_evidence_after_finish(self):
        self.init()
        report = self.workspace / "report.txt"
        source = self.workspace / "inventory.csv"
        report.write_text("Items: 4\n", encoding="utf-8")
        source.write_text("count\n4\n", encoding="utf-8")
        check = str(self.status()["checks"][0]["id"])
        proof = ("prove", "--check", check, "--file", report.name, "--file", source.name,
                 "--observed", "Report total matches inventory")
        self.mutate(*proof)
        self.assertEqual(self.status()["checks"][0]["status"], "current")
        source.write_text("count\n5\n", encoding="utf-8")
        self.assertEqual(self.status()["checks"][0]["status"], "changed")
        self.mutate("finish", ok=False)

        source.write_text("count\n4\n", encoding="utf-8")
        self.mutate(*proof)
        self.mutate("finish")
        report.unlink()
        drift = self.status()
        self.assertEqual(drift["state"], "review")
        self.assertEqual(drift["checks"][0]["status"], "missing")

    def test_only_one_writer_can_commit_against_a_shared_revision(self):
        self.init("The report exists", "The source exists")
        (self.workspace / "counts.txt").write_text("4\n", encoding="utf-8")
        start = self.status()

        def prove(check):
            return self.invoke("prove", "--rev", str(start["revision"]), "--check", str(check["id"]),
                               "--file", "counts.txt", "--observed", "Count present")

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(prove, start["checks"]))
        self.assertEqual(sum(result.returncode == 0 for result in results), 1,
                         [(result.stdout, result.stderr) for result in results])
        checks = self.status()["checks"]
        self.assertCountEqual([check["status"] for check in checks], ["current", "unverified"])
        # The losing writer can obtain a fresh revision and finish its own check.
        remaining = next(check for check in checks if check["status"] == "unverified")
        self.mutate("prove", "--check", str(remaining["id"]), "--file", "counts.txt",
                    "--observed", "Independently checked count")
        self.mutate("finish")

    def test_extra_delivery_invalidates_directory_membership_proof(self):
        self.init("Exactly one correct delivery is present")
        outbox = self.workspace / "outbox"
        outbox.mkdir()
        (outbox / "catalog.txt").write_text("four items", encoding="utf-8")
        self.mutate("prove", "--check", "1", "--listing", "outbox", "--file", "outbox/catalog.txt",
                    "--observed", "Read the correct catalog and enumerated the sole delivery")
        self.mutate("finish")
        duplicate = outbox / "unexpected-copy.txt"
        duplicate.write_text("four items", encoding="utf-8")
        status = self.status()
        self.assertEqual(status["state"], "review")
        self.assertEqual([item["status"] for item in status["checks"][0]["files"]],
                         ["current", "changed"])

    def test_record_and_proof_commit_together_or_stay_pending(self):
        self.init()
        self.start_step()
        before = self.status()
        args = ("record", "--observed", "Read four items", "--next", "Finish", "--check", "1",
                "--file", "report.txt")
        self.mutate(*args, ok=False)
        self.assertEqual(self.status(), before)
        (self.workspace / "report.txt").write_text("four", encoding="utf-8")
        self.mutate(*args)
        saved = self.status()
        self.assertEqual(saved["revision"], before["revision"] + 1)
        self.assertIsNone(saved["pending"])
        self.assertEqual(saved["checks"][0]["status"], "current")
        self.mutate("finish")

    def test_unknown_effect_cannot_be_combined_with_proof(self):
        self.init()
        self.mutate("begin", "--action", "Send", "--expect", "Receipt", "--key", "receipt-1",
                    "--lookup", "Read receipt-1")
        self.mutate("record", "--observed", "Timeout", "--next", "Inspect", "--effect", "unknown",
                    "--check", "1", "--listing", ".", ok=False)
        self.assertIsNotNone(self.status()["pending"])
        self.assertEqual(self.status()["checks"][0]["status"], "unverified")

    def test_scoped_block_survives_restart_allows_work_and_prevents_false_finish(self):
        self.init()
        self.mutate("block", "--item", "delivery", "--reason", "Session expired",
                    "--until", "Account check reports ready")
        self.start_step()
        self.record_count()
        (self.workspace / "local.txt").write_text("four", encoding="utf-8")
        self.mutate("prove", "--check", "1", "--file", "local.txt", "--observed", "Local output inspected")
        self.mutate("finish", ok=False)
        self.mutate("unblock", "--item", "other", "--observed", "Ready", ok=False)
        self.assertEqual(self.status()["blocked_items"][0]["item"], "delivery")
        self.mutate("unblock", "--item", "delivery", "--observed", "Account check reports ready")
        self.mutate("finish")

    def test_brief_reports_both_digests_and_keeps_all_unresolved_evidence(self):
        self.init()
        for name in ("stable", "changed", "gone"):
            (self.workspace / name).write_bytes(b"old")
        self.mutate("prove", "--check", "1", "--observed", "Inspected all three",
                    "--file", "stable", "--file", "changed", "--file", "gone")
        self.mutate("finish")
        (self.workspace / "changed").write_bytes(b"new")
        (self.workspace / "gone").unlink()
        brief = json.loads(self.call("status", "--brief").stdout)
        self.assertEqual(brief["state"], "review")
        check = brief["checks"][0]
        self.assertEqual(check["evidence_count"], 3)
        changed, gone = check["discrepancies"]
        self.assertEqual(changed["path"], "changed")
        self.assertEqual(changed["sha256"], hashlib.sha256(b"old").hexdigest())
        self.assertEqual(changed["current_sha256"], hashlib.sha256(b"new").hexdigest())
        self.assertEqual((gone["path"], gone["status"]), ("gone", "missing"))
        self.assertEqual(len(self.status()["checks"][0]["files"]), 3)

    def test_proof_cannot_use_journal_files_or_escape_the_workspace(self):
        self.init()
        files = [path for path in self.workspace.rglob("*") if path.is_file()]
        self.assertTrue(files, "init must leave durable state in the workspace")
        state_file = max(files, key=lambda path: path.stat().st_size)
        outside = self.scratch / "outside.txt"
        outside.write_text("4\n", encoding="utf-8")
        check = str(self.status()["checks"][0]["id"])
        for path in (state_file.relative_to(self.workspace), Path("../outside.txt"), outside):
            with self.subTest(path=path):
                self.mutate("prove", "--check", check, "--file", str(path), "--observed", "Count present", ok=False)
        self.assertEqual(self.status()["checks"][0]["status"], "unverified")

    def test_runs_in_one_workspace_have_independent_state(self):
        self.init("First check", "Second check", run="audit")
        self.init(limit=1)
        audit = self.status("audit")
        self.start_step()
        observed = self.status("audit")
        for field in ("revision", "checks", "pending", "used", "limit", "state"):
            self.assertEqual(observed[field], audit[field], field)
        self.assertEqual(len(audit["checks"]), 2)
        self.assertEqual(self.status()["used"], 1)


if __name__ == "__main__":
    unittest.main()
