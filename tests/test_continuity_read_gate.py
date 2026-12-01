"""Exercise the installed-style receipt CLI and enforce parity between copies."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent
import unittest


SKILLS = Path(__file__).resolve().parents[1] / ".claude" / "skills"
PICKUP = SKILLS / "pickup" / "scripts" / "validate_read_gate.py"
FRESH = SKILLS / "handoff-fresh" / "scripts" / "validate_read_gate.py"


class ReadGateTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def write(self, location, text):
        path = self.root / location
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dedent(text).lstrip("\n"), encoding="utf-8")
        return path

    def validate(self, *args, receipt="", script=PICKUP):
        return subprocess.run(
            [sys.executable, str(script), *map(str, args)], cwd=self.root,
            input=dedent(receipt), text=True, capture_output=True,
        )

    def assert_pass(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Status: PASS", result.stdout)

    def assert_fail(self, result, message):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stdout + result.stderr)
        self.assertIn("Status: FAIL", result.stdout + result.stderr)

    def test_copy_parity(self):
        self.assertEqual(PICKUP.read_bytes(), FRESH.read_bytes())

    def test_legacy_bundle_file_and_default_order(self):
        self.write(".handoff-fresh/current/read-receipt.md", """
            # Read receipt
            - [x] handoff.md — Read gate before prep.
            - [x] claude.md — Source boundaries.
            - [x] todo.md — Review the header.
            - [x] state.md — Checkout recorded.
            - [x] context.md — Local test only.
        """)
        self.assert_pass(self.validate(script=FRESH))
        result = self.validate("--list-required", script=FRESH)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["handoff.md", "claude.md", "todo.md", "state.md", "context.md"])

    def test_legacy_bundle_blocks_missing_unchecked_and_placeholder(self):
        result = self.validate("--receipt", "-", script=FRESH, receipt="""
            - [x] handoff.md — Read gate before prep.
            - [x] claude.md —
            - [ ] todo.md — Review the header.
            - [x] state.md — <takeaway>
        """)
        for message in ("claude.md takeaway is empty", "todo.md is not checked",
                        "state.md takeaway is empty", "context.md entry is missing"):
            self.assert_fail(result, message)

    def test_bundle_relative_paths_ignore_receipt_file_location(self):
        bundle = self.root / "transfer" / "current"
        receipt = self.write("receipt.md", f"""
            - [x] {bundle / 'handoff.md'} — Read gate before prep.
            - [x] ./claude.md — Source boundaries.
            - [x] todo.md — Review the header.
            - [x] state.md — Checkout recorded.
            - [x] context.md — Local test only.
        """)
        self.assert_pass(self.validate("--bundle-dir", bundle, "--receipt", receipt, script=FRESH))

    def test_same_basename_requires_both_full_paths(self):
        handoff = self.write("HANDOFF.md", """
            # Context Handoff — 2026-11-24
            ## First Steps (Read in Order)
            1. Read `backend/config.md`.
            2. Read `frontend/config.md`.
        """)
        command = ("--receipt", "-", "--required-from-firststeps", handoff)
        for alias in ("elsewhere/config.md", "config.md", "frontend/Config.md"):
            with self.subTest(alias=alias):
                result = self.validate(*command, receipt=f"""
                    - [x] backend/config.md — Backend cache size.
                    - [x] {alias} — Unrelated config.
                """)
                self.assert_fail(result, "frontend/config.md entry is missing")
        result = self.validate(*command, receipt="""
            - [x] backend/config.md — Backend cache size.
            - [ ] frontend/config.md — Frontend remains unread.
        """)
        self.assert_fail(result, "frontend/config.md is not checked")
        self.assert_pass(self.validate(*command, receipt="""
            - [x] backend/config.md — Backend cache size.
            - [x] frontend/config.md — Frontend refresh cadence.
        """))

    def test_repeated_normalized_path_only_requires_one_receipt(self):
        handoff = self.write("HANDOFF.md", """
            ## First Steps
            1. Read `docs/./build.md`.
            2. Read `docs/old/../build.md`.
        """)
        result = self.validate("--receipt", "-", "--required-from-firststeps", handoff,
                               receipt="- [x] docs/build.md — Supported targets.")
        self.assert_pass(result)
        self.assertIn("Required (1): docs/build.md", result.stdout)

    def test_duplicate_unchecked_row_does_not_get_masked(self):
        result = self.validate("--receipt", "-", "--required-list", "docs/build.md", receipt="""
            - [x] docs/build.md — Target names.
            - [ ] docs/archive/../build.md — Contradictory receipt.
        """)
        self.assert_fail(result, "docs/build.md is not checked")

    def test_cli_explicit_paths_and_empty_list(self):
        for value in ("", " ", ", ,"):
            with self.subTest(value=value):
                result = self.validate("--receipt", "-", "--required-list", value)
                self.assert_fail(result, "No required file paths were selected")
        self.assert_pass(self.validate("--receipt", "-", "--required-list", "src/main.py, config/Makefile", receipt="""
            - [X] src/main.py — Entry path.
            - [x] config/Makefile — Local build rule.
        """))
        result = self.validate("--receipt", "-", "--required-list", "main.py", receipt="- [x] src/main.py — Entry.")
        self.assert_fail(result, "main.py entry is missing")

    def test_handoff_relative_absolute_and_markdown_wrapped_paths(self):
        handoff = self.write("next/HANDOFF.md", f"""
            # Context Handoff — 2026-11-24
            ## READ FIRST (in order)
            1. Read `../README.md` — project-wide scope.
            2) Read [configuration](<docs/new guide.md> "Guide") for setup.
            3. Read '{self.root / 'STATE.md'}'.
            4. Read `.tool-versions`.
            5. Read `tools/Makefile`.
            6. Read [decision](docs/decision%20records.md?view=detail#retry-choice).
               - Supplemental explanation.
        """)
        command = ("--required-from-firststeps", handoff)
        self.assert_pass(self.validate("--receipt", "-", *command, receipt=f"""
            - [x] {self.root / 'README.md'} — Project-wide scope.
            * [x] `docs/new guide.md` — Local configuration.
            + [X] ../STATE.md — Recorded state.
            4. [x] `.tool-versions` — Required Python version.
            - [x] tools/Makefile — Lint target.
            - [x] [decision file](<docs/decision records.md>) — Retry choice.
        """))
        result = self.validate("--list-required", *command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "../README.md", "docs/new guide.md", str(self.root / "STATE.md"),
            ".tool-versions", "tools/Makefile", "docs/decision records.md",
        ])

    def test_newest_explicit_date_wins_regardless_of_order(self):
        handoff = self.write("HANDOFF.md", """
            # Dated handoffs
            ## Session — 2026-11-24
            ### First Steps (Read in Order)
            - `docs/RECENT.md` — Current plan.
            ## Session — 2026-10-05
            ### First Steps (Read in Order)
            - `docs/OLD.md` — Historical plan.
        """)
        command = ("--receipt", "-", "--required-from-firststeps", handoff)
        self.assert_fail(self.validate(*command, receipt="- [x] docs/OLD.md — Historical plan."),
                         "docs/RECENT.md entry is missing")
        self.assert_pass(self.validate(*command, receipt="- [x] docs/RECENT.md — Current plan."))

    def test_explicit_current_overrides_dates_and_archived_sections(self):
        handoff = self.write("HANDOFF.md", """
            # Session [current] — 2026-10-03
            ## First Steps
            1. `ACTIVE.md`
            # Session — 2026-11-28
            ## First Steps
            1. `NEWER.md`
            # Session [historical]
            ## First Steps
            1. `ARCHIVE.md`
        """)
        self.assert_pass(self.validate("--receipt", "-", "--required-from-firststeps", handoff,
                                       receipt="- [x] ACTIVE.md — Current scope."))

    def test_current_can_be_marked_in_first_steps_heading(self):
        for title in ("[current] First Steps", "First Steps — Current"):
            with self.subTest(title=title):
                handoff = self.write("HANDOFF.md", f"""
                    ## {title}
                    1. `ACTIVE.md`
                    ## First Steps
                    1. `OTHER.md`
                """)
                self.assert_pass(self.validate("--receipt", "-", "--required-from-firststeps", handoff,
                                               receipt="- [x] ACTIVE.md — Current scope."))

    def test_distinct_undated_tied_mixed_or_multiple_current_eras_are_ambiguous(self):
        for first, second in (("", ""), ("2026-11-24", ""), ("2026-11-24", "2026-11-24"),
                              ("[current]", "(current)")):
            with self.subTest(first=first, second=second):
                handoff = self.write("HANDOFF.md", f"""
                    # Session {first}
                    ## First Steps
                    1. `docs/A.md`
                    # Session {second}
                    ## First Steps
                    1. `docs/B.md`
                """)
                self.assert_fail(self.validate("--list-required", "--required-from-firststeps", handoff),
                                 "Ambiguous First Steps sections")

    def test_same_undated_read_lists_are_safe_for_legacy_input(self):
        handoff = self.write("HANDOFF.md", """
            ## First Steps
            1. Read `docs/plan.md`.
            ## First Steps
            1. Read `./docs/plan.md`.
        """)
        self.assert_pass(self.validate("--receipt", "-", "--required-from-firststeps", handoff,
                                       receipt="- [x] docs/plan.md — Shared plan."))

    def test_empty_current_section_cannot_fall_back_to_historical_section(self):
        handoff = self.write("HANDOFF.md", """
            ## First Steps (current)
            No paths recorded.
            ## First Steps — 2026-10-01
            1. `OLD.md`
        """)
        self.assert_fail(self.validate("--receipt", "-", "--required-from-firststeps", handoff,
                                       receipt="- [x] OLD.md — Historical."), "No required file paths")

    def test_fences_and_comments_do_not_supply_steps_or_receipt_rows(self):
        handoff = self.write("HANDOFF.md", """
            ## First Steps
            1. `README.md`
            ### Usage example
            ```markdown
            ## First Steps [current]
            1. `EXAMPLE.md`
            ```
            <!--
            ## First Steps [current]
            1. `COMMENT.md`
            -->
        """)
        args = ("--receipt", "-", "--required-from-firststeps", handoff)
        self.assert_pass(self.validate(*args, receipt="- [x] README.md — Scope."))
        self.assert_fail(self.validate(*args, receipt="""
            ```markdown
            - [x] README.md — Template row.
            ```
        """), "README.md entry is missing")

    def test_invalid_first_steps_path_fails_instead_of_validating_partial_list(self):
        handoff = self.write("HANDOFF.md", """
            ## First Steps
            1. `README.md`
            2. [External guide](https://example.invalid/guide.md)
        """)
        self.assert_fail(self.validate("--receipt", "-", "--required-from-firststeps", handoff,
                                       receipt="- [x] README.md — Scope."), "local file path")


if __name__ == "__main__":
    unittest.main()
