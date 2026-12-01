"""Regression tests for the producer-side file availability check."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "check_recipient_files.py"
CANONICAL = "<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff -->\n"
FIRST_STEPS = "## First Steps (Read in Order)\n1. Read `README.md` — context\n"
VERIFY = "## Verify Block\n| Command | Check | Expected |\n| Create marker | `touch ran` | Success |\n"
NO_INPUTS = "## Verify Inputs\nNone — Git identity checks only.\n"


class RecipientFilesTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.recipient = self.workspace / "recipient"
        self.recipient.mkdir()
        (self.recipient / "README.md").touch()
        self.artifact = self.workspace / "handoff.md"

    def check(self, artifact, *options, manifest=None):
        self.artifact.write_text(artifact, encoding="utf-8")
        destination = (
            ["--recipient-root", str(self.recipient)]
            if manifest is None
            else ["--recipient-manifest", str(manifest)]
        )
        return subprocess.run(
            [sys.executable, str(CHECKER), "--artifact", str(self.artifact), *options, *destination],
            cwd=self.recipient,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_missing_verification_file_in_recipient(self):
        producer_notes = self.workspace / "SESSION-NOTES.md"
        producer_notes.touch()
        inputs = "## Verify Inputs\n1. `SESSION-NOTES.md` — archive comparison\n"
        result = self.check(CANONICAL + FIRST_STEPS + inputs + VERIFY)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Unavailable: SESSION-NOTES.md", result.stdout)
        self.assertFalse((self.recipient / "ran").exists())

    def test_manifest_membership_is_reported_without_opening_recipient_files(self):
        inputs = "## Verify Inputs\n1. `delivered.csv` — archive comparison\n"
        manifest = self.workspace / "delivery.txt"
        manifest.write_text("README.md\ndelivered.csv\n", encoding="utf-8")
        result = self.check(CANONICAL + FIRST_STEPS + inputs + VERIFY, manifest=manifest)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("membership only", result.stdout)
        self.assertFalse((self.recipient / "delivered.csv").exists())

    def test_rejects_ambiguous_or_missing_declarations(self):
        for document in (
            FIRST_STEPS + FIRST_STEPS + NO_INPUTS,
            FIRST_STEPS.replace("(Read in Order)", "(Before starting)") + NO_INPUTS,
            FIRST_STEPS + VERIFY,
            FIRST_STEPS + "## Verify Inputs\n" + VERIFY,
            FIRST_STEPS + "## Verify Inputs\n- `README.md`\n" + VERIFY,
            FIRST_STEPS + NO_INPUTS + "1. `README.md`\n" + VERIFY,
            FIRST_STEPS + "## Verify Inputs\n1. `../README.md`\n" + VERIFY,
        ):
            with self.subTest(document=document):
                result = self.check(CANONICAL + document)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertNotIn("PASS", result.stdout)

    def test_fresh_state_with_fixed_reads_and_fenced_quarantine(self):
        state = NO_INPUTS + VERIFY + "\n## Notes\n```markdown\n" + FIRST_STEPS + "```\n"
        result = self.check(state, "--require", "README.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        missing_canonical_reads = self.check(CANONICAL + state, "--require", "README.md")
        self.assertEqual(missing_canonical_reads.returncode, 2)
        self.assertFalse((self.recipient / "ran").exists())

    def test_commented_headings_and_code_fences_do_not_change_required_paths(self):
        comment = "<!--\n" + FIRST_STEPS + NO_INPUTS + "```text\n-->\n"
        inputs = "## Verify Inputs\n1. `missing.json` — required fixture\n"
        result = self.check(CANONICAL + comment + FIRST_STEPS + inputs + comment + VERIFY)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Unavailable: missing.json", result.stdout)

        result = self.check(CANONICAL + FIRST_STEPS + comment + VERIFY)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("Verify Inputs declaration is missing", result.stderr)

    def test_follow_internal_symlink_and_refuse_escape(self):
        (self.workspace / "private.md").touch()
        (self.recipient / "safe.md").symlink_to("README.md")
        (self.recipient / "unsafe.md").symlink_to("../private.md")
        inputs = "## Verify Inputs\n1. `safe.md`\n2. `unsafe.md`\n"
        result = self.check(CANONICAL + FIRST_STEPS + inputs + VERIFY)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Unavailable: unsafe.md", result.stdout)
        self.assertNotIn("Unavailable: safe.md", result.stdout)
        self.assertFalse((self.recipient / "ran").exists())
