"""Regression tests for the producer-side file availability check."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "check_recipient_files.py"
CANONICAL = "<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff -->\n"
FIRST_STEPS = "## First Steps (Read in Order)\n1. Read `README.md` — context\n"
VERIFY = "## Verify Block\n| Command | Check | Expected |\n| Create marker | `touch ran` | Success |\n"
NO_INPUTS = "## Verify Inputs\nNone — Git identity checks only.\n"
FRESH_READS = ("handoff.md", "claude.md", "todo.md", "state.md", "context.md")


class RecipientFilesTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.recipient = self.workspace / "recipient"
        self.recipient.mkdir()
        (self.recipient / "README.md").touch()
        self.artifact = self.workspace / "handoff.md"

    def check(self, artifact, *options, manifest=None, artifact_path=None):
        artifact_path = artifact_path or self.artifact
        artifact_path.write_text(artifact, encoding="utf-8")
        destination = (
            ["--recipient-root", str(self.recipient)]
            if manifest is None
            else ["--recipient-manifest", str(manifest)]
        )
        return subprocess.run(
            [sys.executable, str(CHECKER), "--artifact", str(artifact_path), *options, *destination],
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

    def fresh_projection(self, bundle_path):
        stage = self.workspace / "staged-bundle"
        stage.mkdir()
        for name in FRESH_READS:
            (stage / name).write_text(f"Draft content for {name}\n", encoding="utf-8")
        bridge = self.workspace / "staged-bridge.md"
        bridge.write_text(f"Read `{bundle_path}/handoff.md`.\n", encoding="utf-8")
        required = ["--require", "HANDOFF.md"]
        for name in FRESH_READS:
            required.extend(["--require", f"{bundle_path}/{name}"])
        projection = ["--staged-bundle", str(stage), "--bundle-path", bundle_path,
                      "--staged-bridge", str(bridge)]
        return stage, bridge, required, projection

    def test_first_fresh_publish_checks_stage_and_then_actual_root(self):
        bundle_path = "continuation/release"
        stage, bridge, required, projection = self.fresh_projection(bundle_path)
        evidence = "## Verify Inputs\n1. `README.md`\n" + VERIFY
        result = self.check(evidence, *required, *projection, artifact_path=stage / "state.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("prepublication", result.stdout)
        self.assertFalse((self.recipient / bundle_path).exists())
        self.assertFalse((self.recipient / "HANDOFF.md").exists())

        bundle = self.recipient / bundle_path
        shutil.copytree(stage, bundle)
        shutil.copyfile(bridge, self.recipient / "HANDOFF.md")
        result = self.check(evidence, *required, artifact_path=bundle / "state.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("prepublication", result.stdout)

        (bundle / "context.md").unlink()
        result = self.check(evidence, *required, artifact_path=bundle / "state.md")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"Unavailable: {bundle_path}/context.md", result.stdout)

    def test_fresh_refresh_cannot_use_dependency_from_existing_bundle(self):
        bundle_path = ".handoff-fresh/current"
        stage, bridge, required, projection = self.fresh_projection(bundle_path)
        bundle = self.recipient / bundle_path
        shutil.copytree(stage, bundle)
        shutil.copyfile(bridge, self.recipient / "HANDOFF.md")
        (bundle / "evidence.json").write_text("prior verification evidence\n", encoding="utf-8")
        evidence = f"## Verify Inputs\n1. `{bundle_path}/evidence.json`\n" + VERIFY
        existing = self.check(evidence, *required, artifact_path=bundle / "state.md")
        self.assertEqual(existing.returncode, 0, existing.stderr)
        result = self.check(evidence, *required, *projection, artifact_path=stage / "state.md")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"Unavailable: {bundle_path}/evidence.json", result.stdout)
        self.assertEqual((bundle / "evidence.json").read_text(), "prior verification evidence\n")

        stale_artifact = self.check(evidence, *required, *projection, artifact_path=bundle / "state.md")
        self.assertEqual(stale_artifact.returncode, 2, stale_artifact.stdout)
        self.assertIn("staged bundle", stale_artifact.stderr)

        (self.recipient / "linked-evidence.json").symlink_to(f"{bundle_path}/evidence.json")
        alias = "## Verify Inputs\n1. `linked-evidence.json`\n" + VERIFY
        result = self.check(alias, *required, *projection, artifact_path=stage / "state.md")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Unavailable: linked-evidence.json", result.stdout)

    def test_projected_bundle_cannot_resolve_outside_recipient(self):
        destination_parent = self.workspace / "outside-recipient"
        destination_parent.mkdir()
        (self.recipient / "handoffs").symlink_to(destination_parent, target_is_directory=True)
        stage, _, required, projection = self.fresh_projection("handoffs/release")
        result = self.check(NO_INPUTS + VERIFY, *required, *projection, artifact_path=stage / "state.md")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("resolve inside the recipient checkout", result.stderr)

    def test_projected_bundle_cannot_alias_another_checkout_path(self):
        stage, _, required, projection = self.fresh_projection("handoffs/release")
        prior = self.recipient / "prior" / "release"
        shutil.copytree(stage, prior)
        parent = self.recipient / "handoffs"
        parent.symlink_to("prior", target_is_directory=True)
        with self.subTest(link="ancestor"):
            result = self.check(NO_INPUTS + VERIFY, *required, *projection, artifact_path=stage / "state.md")
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("keep its checkout-relative path", result.stderr)

        parent.unlink()
        parent.mkdir()
        (parent / "release").symlink_to("../prior/release", target_is_directory=True)
        with self.subTest(link="final bundle"):
            result = self.check(NO_INPUTS + VERIFY, *required, *projection, artifact_path=stage / "state.md")
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("keep its checkout-relative path", result.stderr)

    def test_projected_bridge_cannot_replace_an_existing_symlink(self):
        stage, _, required, projection = self.fresh_projection("handoffs/release")
        (self.recipient / "prior.md").write_text("Previous handoff\n", encoding="utf-8")
        (self.recipient / "HANDOFF.md").symlink_to("prior.md")
        result = self.check(NO_INPUTS + VERIFY, *required, *projection, artifact_path=stage / "state.md")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("final HANDOFF.md must not be a symlink", result.stderr)

    def test_projected_bridge_must_survive_bundle_renames(self):
        bundle_path = ".handoff-fresh/current"
        stage, bridge, required, projection = self.fresh_projection(bundle_path)
        prior = self.recipient / bundle_path
        shutil.copytree(stage, prior)
        for directory in (prior, stage):
            with self.subTest(directory=directory):
                draft = directory / "draft-bridge.md"
                shutil.copyfile(bridge, draft)
                projection[-1] = str(draft)
                result = self.check(NO_INPUTS + VERIFY, *required, *projection, artifact_path=stage / "state.md")
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("outside staged and final bundle directories", result.stderr)
