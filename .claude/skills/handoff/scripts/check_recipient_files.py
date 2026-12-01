#!/usr/bin/env python3
"""Check declared handoff file dependencies without executing Verify commands."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path, PurePosixPath


HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*$")
FIRST_STEPS = re.compile(r"^first steps(?:\s*\(read in order\))?$", re.IGNORECASE)
CANONICAL_MARKER = re.compile(r"^<!-- HANDOFF-SCHEMA \S+ producer=handoff -->$")
NO_INPUTS = re.compile(r"^\s*None\s+—\s+\S")
ITEM = re.compile(
    r"^\s*\d+\.\s+(?:read\s+)?(?:`([^`]+)`|\[[^\]]+\]\(([^)]+)\)|([^`\[\s]+))"
    r"(?:\s+[—-]\s+\S.*)?\s*$",
    re.IGNORECASE,
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def relative_file(value: str) -> PurePosixPath:
    """Accept only named files inside the recipient's checkout."""
    path = PurePosixPath(value)
    if (
        not path.parts
        or path.is_absolute()
        or ".." in path.parts
        or "\\" in value
        or ":" in value
        or value.endswith("/")
    ):
        raise ValueError("file inputs must be checkout-relative paths")
    return path


def strip_comments(line: str, in_comment: bool) -> tuple[str, bool]:
    visible = []
    while line:
        if in_comment:
            _, end, line = line.partition("-->")
            if not end:
                break
            in_comment = False
        else:
            text, start, line = line.partition("<!--")
            visible.append(text)
            in_comment = bool(start)
    return "".join(visible), in_comment


def artifact_files(text: str, require_first_steps: bool) -> list[PurePosixPath]:
    """Read unambiguous First Steps and Verify Inputs declarations."""
    lines = text.splitlines()
    canonical = bool(lines and CANONICAL_MARKER.match(lines[0]))
    sections: dict[str, list[PurePosixPath]] = {}
    verify_block = False
    no_verify_inputs = False
    section = None
    fence = None
    in_comment = False
    for line in lines:
        if fence is not None:
            boundary = FENCE.match(line)
            if boundary:
                marker, rest = boundary.groups()
                if marker[0] == fence[0] and len(marker) >= len(fence) and not rest.strip():
                    fence = None
            continue
        line, in_comment = strip_comments(line, in_comment)
        boundary = FENCE.match(line)
        if boundary:
            fence = boundary.group(1)
            continue

        heading = HEADING.match(line)
        if heading:
            title = heading.group(1).casefold()
            section = None
            if FIRST_STEPS.fullmatch(title):
                section = "First Steps"
            elif title == "verify inputs":
                section = "Verify Inputs"
            elif title == "verify block":
                if verify_block:
                    raise ValueError("duplicate Verify Block section")
                verify_block = True
            elif title.startswith(("first steps", "read first", "verify inputs", "verify block")):
                raise ValueError("use the documented First Steps, Verify Inputs or Verify Block heading")
            if section:
                if section in sections:
                    raise ValueError(f"duplicate {section} declaration")
                sections[section] = []
            continue

        if section:
            item = ITEM.match(line)
            if item:
                code, link, bare = item.groups()
                sections[section].append(relative_file(code or link or bare))
            elif section == "Verify Inputs" and NO_INPUTS.match(line):
                if no_verify_inputs:
                    raise ValueError("duplicate 'None' declaration in Verify Inputs")
                no_verify_inputs = True
            elif line.strip():
                raise ValueError(f"expected a numbered file entry in {section}")

    if in_comment or fence is not None:
        raise ValueError("unclosed HTML comment or code fence in artifact")
    expects_first_steps = canonical or require_first_steps or "First Steps" in sections
    if expects_first_steps and not sections.get("First Steps"):
        raise ValueError("First Steps has no numbered file entries")
    if (canonical or verify_block) and "Verify Inputs" not in sections:
        raise ValueError("Verify Inputs declaration is missing")
    if "Verify Inputs" in sections and bool(sections["Verify Inputs"]) == no_verify_inputs:
        raise ValueError("Verify Inputs must list files or say 'None — <reason>'")
    return [path for group in sections.values() for path in group]


def available_in_root(
    root: Path, path: PurePosixPath, *, replaced: tuple[PurePosixPath, ...] = (),
) -> bool:
    try:
        target = (root / path).resolve(strict=True)
        relative = target.relative_to(root)
        if any(relative.is_relative_to(replaced_path) for replaced_path in replaced):
            return False
        return target.is_file() and os.access(target, os.R_OK)
    except (OSError, RuntimeError, ValueError):
        return False


def missing_in_projection(
    files: list[PurePosixPath], root: Path, bundle_path: PurePosixPath,
    staged_bundle: Path, staged_bridge: Path,
) -> list[PurePosixPath]:
    bridge = PurePosixPath("HANDOFF.md")
    bridge_available = (
        not staged_bridge.is_symlink()
        and staged_bridge.is_file()
        and os.access(staged_bridge, os.R_OK)
    )
    missing = []
    for path in files:
        if path == bridge:
            available = bridge_available
        elif path.is_relative_to(bundle_path):
            available = available_in_root(staged_bundle, path.relative_to(bundle_path))
        else:
            available = available_in_root(root, path, replaced=(bridge, bundle_path))
        if not available:
            missing.append(path)
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, help="Read First Steps and Verify Inputs here")
    parser.add_argument("--require", action="append", default=[], metavar="FILE")
    receiver = parser.add_mutually_exclusive_group(required=True)
    receiver.add_argument("--recipient-root", type=Path)
    receiver.add_argument("--recipient-manifest", type=Path, help="One confirmed relative file per line")
    parser.add_argument("--staged-bundle", type=Path, help="Draft directory for a fresh publication")
    parser.add_argument("--bundle-path", help="Final checkout-relative path of the staged bundle")
    parser.add_argument("--staged-bridge", type=Path, help="Draft for the root HANDOFF.md")
    args = parser.parse_args()

    try:
        projection_flags = (args.staged_bundle, args.bundle_path, args.staged_bridge)
        projected = any(flag is not None for flag in projection_flags)
        if projected and (args.recipient_root is None or not all(projection_flags)):
            raise ValueError("projection needs --recipient-root, --staged-bundle, --bundle-path and --staged-bridge")
        if projected:
            stage = args.staged_bundle.resolve(strict=True)
            bundle_path = relative_file(args.bundle_path)
            if not stage.is_dir() or bundle_path.parts[0].casefold() == "handoff.md":
                raise ValueError("expected a staged bundle directory and non-overlapping final bundle path")
            if args.artifact and not args.artifact.resolve(strict=True).is_relative_to(stage):
                raise ValueError("projection must read its artifact from the staged bundle")

        files = [relative_file(value) for value in args.require]
        if args.artifact:
            files.extend(artifact_files(
                args.artifact.read_text(encoding="utf-8"),
                require_first_steps=not args.require,
            ))
        if not files:
            raise ValueError("no files declared; pass --artifact or --require")
        files = list(dict.fromkeys(files))

        if args.recipient_root is not None:
            root = args.recipient_root.resolve(strict=True)
            if not root.is_dir():
                raise ValueError("recipient root must be a directory")
            if projected:
                final_path = root / bundle_path
                final_bundle = final_path.resolve()
                if not final_bundle.is_relative_to(root) or final_bundle == root:
                    raise ValueError("final bundle must resolve inside the recipient checkout")
                if final_bundle != final_path:
                    raise ValueError("final bundle must keep its checkout-relative path without symlink aliases")
                if final_bundle.exists() and not final_bundle.is_dir():
                    raise ValueError("final bundle path must be a directory")
                if stage.is_relative_to(final_bundle) or final_bundle.is_relative_to(stage):
                    raise ValueError("staged and final bundle directories must be separate")
                final_bridge = root / "HANDOFF.md"
                if final_bridge.is_symlink():
                    raise ValueError("final HANDOFF.md must not be a symlink")
                draft_bridge = args.staged_bridge.resolve()
                if draft_bridge == final_bridge:
                    raise ValueError("staged and final bridge paths must be separate")
                if draft_bridge.is_relative_to(final_bundle) or draft_bridge.is_relative_to(stage):
                    raise ValueError("staged bridge must be outside staged and final bundle directories")
                checked_against = "staged package and supplied recipient root (prepublication)"
                missing = missing_in_projection(files, root, bundle_path, stage, args.staged_bridge)
            else:
                checked_against = "supplied recipient root"
                missing = [path for path in files if not available_in_root(root, path)]
        else:
            checked_against = "supplied recipient manifest (membership only)"
            manifest = args.recipient_manifest.read_text(encoding="utf-8").splitlines()
            available = {relative_file(line.strip()) for line in manifest if line.strip()}
            missing = [path for path in files if path not in available]
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Recipient file check could not run: {error}", file=sys.stderr)
        return 2

    status = "FAIL" if missing else "PASS"
    print(f"{status}: {len(files) - len(missing)}/{len(files)} declared files in {checked_against}")
    for path in missing:
        print(f"- Unavailable: {path}")
    return int(bool(missing))


if __name__ == "__main__":
    sys.exit(main())
