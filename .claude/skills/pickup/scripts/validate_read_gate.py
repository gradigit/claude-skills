#!/usr/bin/env python3
"""Validate the paths and takeaways in a continuity read receipt.

Keep the copies in pickup and handoff-fresh byte-identical. Each skill ships
its own copy so the validator works when either skill is installed on its own.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import unquote

REQUIRED_FILES = ["handoff.md", "claude.md", "todo.md", "state.md", "context.md"]

LIST_MARKER = r"(?:\d+[.)]|[-+*])"
FIRSTSTEPS_ITEM = re.compile(rf"^(?P<indent>[ \t]*){LIST_MARKER}\s+(?P<body>.*)$")
RECEIPT_ITEM = re.compile(rf"^\s*{LIST_MARKER}\s*\[(?P<check>[xX ])\]\s*(?P<body>.*)$")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+)$")
FIRSTSTEPS_HEADING = re.compile(
    r"^(?:(?:current|active|\[(?:current|active)\])\s+)?(?:first steps|read first)\b", re.IGNORECASE
)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
CURRENT = re.compile(
    r"\[(?:current|active)\]|\((?:current|active)\)|"
    r"^(?:current|active)\s+(?:handoff|era|session|first steps|read first)\b|"
    r"[—–:]\s*(?:current|active)\s*$",
    re.IGNORECASE,
)
HISTORICAL = re.compile(
    r"\[(?:historical|archived|superseded)\]|\((?:historical|archived|superseded)\)|"
    r"^(?:historical|archived|superseded)\s+(?:handoff|era|session)\b",
    re.IGNORECASE,
)
LINK_PATH = re.compile(r"^\[[^\]\n]+\]\(\s*(<[^>]+>|[^)\s]+)(?:\s+(['\"]).*?\2)?\s*\)")
WRAPPED_PATH = re.compile(r"^(?:(`+)(.+?)\1|(['\"])(.+?)\3|<([^>]+)>)")
BARE_PATH = re.compile(r"^[^\s—–]+")
REMOTE_PATH = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:|^//")


@dataclass
class FirstSteps:
    line: int
    headings: list[str]
    paths: list[str] = field(default_factory=list)
    unreadable_lines: list[int] = field(default_factory=list)
    list_indent: int | None = None

    def authority(self) -> str:
        for heading in reversed(self.headings):
            current = CURRENT.search(heading)
            historical = HISTORICAL.search(heading)
            if current and historical:
                raise ValueError(f"First Steps at line {self.line} has conflicting current and historical markers.")
            if current:
                return "current"
            if historical:
                return "historical"
        return "unspecified"

    def heading_date(self) -> date | None:
        for heading in reversed(self.headings):
            values = set(DATE.findall(heading))
            if len(values) > 1:
                raise ValueError(f"First Steps at line {self.line} has multiple possible heading dates.")
            if values:
                try:
                    return date.fromisoformat(values.pop())
                except ValueError as error:
                    raise ValueError(f"First Steps at line {self.line} has an invalid heading date.") from error
        return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a read-receipt against a required-read list."
    )
    parser.add_argument(
        "--bundle-dir",
        default=".handoff-fresh/current",
        help="Bundle directory containing read-receipt.md (default: .handoff-fresh/current)",
    )
    parser.add_argument(
        "--receipt",
        default=None,
        help="Read receipt file, or '-' to read the receipt from stdin",
    )
    selector = parser.add_mutually_exclusive_group()
    selector.add_argument(
        "--required-list",
        help="Comma-separated full file paths, relative to the current directory",
    )
    selector.add_argument(
        "--required-from-firststeps",
        help="Use the current First Steps section, with paths relative to the handoff's directory",
    )
    parser.add_argument(
        "--list-required",
        action="store_true",
        help="Print the selected paths in order, one per line, without validating a receipt",
    )
    return parser.parse_args()


def takeaway_is_valid(text: str) -> bool:
    t = text.strip()
    if not t.strip("-—–: "):
        return False
    return not (t.startswith("<") and t.endswith(">"))


def validate_path(path: str) -> None:
    if (
        not path
        or path.endswith("/")
        or os.path.normpath(path) in {".", ".."}
        or REMOTE_PATH.match(path)
        or any(ord(char) < 32 for char in path)
    ):
        raise ValueError("Expected a local file path.")


def read_path(text: str) -> tuple[str, str]:
    """Return a local Markdown path token and whatever text follows it."""
    text = text.strip()
    if match := LINK_PATH.match(text):
        target = match[1].removeprefix("<").removesuffix(">")
        path = unquote(re.split(r"[?#]", target, maxsplit=1)[0])
    elif match := WRAPPED_PATH.match(text):
        path = next(value for value in (match[2], match[4], match[5]) if value is not None)
    elif (match := BARE_PATH.match(text)) and text[0] not in "[`'\"<":
        path = match[0].removesuffix(":")
    else:
        raise ValueError("Missing or malformed file path.")
    validate_path(path)
    return path, text[match.end():].strip()


def path_key(path: str, base: Path) -> str:
    # Compare lexical paths without following symlinks or folding case. A receipt
    # identifies the requested path, even when another path points to the same file.
    return os.path.normpath(os.path.join(base, os.path.expanduser(path)))


def required_paths(paths: list[str], base: Path) -> dict[str, str]:
    required = {}
    for path in paths:
        required.setdefault(path_key(path, base), os.path.normpath(path))
    return required


def markdown_lines(source: str):
    fence = ""
    in_comment = False
    for number, line in enumerate(source.splitlines(), start=1):
        if in_comment:
            in_comment = "-->" not in line
            continue
        if not fence and line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line
            continue
        match = FENCE.match(line)
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = ""
            continue
        if match:
            fence = match[1]
            continue
        yield number, line


def firststeps_sections(source: str) -> list[FirstSteps]:
    sections = []
    headings: list[tuple[int, str]] = []
    section = None
    for number, line in markdown_lines(source):
        if heading := HEADING.match(line):
            depth, title = len(heading[1]), heading[2]
            while headings and headings[-1][0] >= depth:
                headings.pop()
            headings.append((depth, title))
            section = None
            if FIRSTSTEPS_HEADING.match(title):
                section = FirstSteps(number, [heading_title for _, heading_title in headings])
                sections.append(section)
            continue
        if section is None or not (item := FIRSTSTEPS_ITEM.match(line)):
            continue
        indent = len(item["indent"].expandtabs(4))
        if section.list_indent is None:
            section.list_indent = indent
        if indent > section.list_indent:
            continue
        body = re.sub(r"^(?:\[[ xX]\]\s*)?(?:read\s+)?", "", item["body"], flags=re.I)
        try:
            path, _ = read_path(body)
            section.paths.append(path)
        except ValueError:
            section.unreadable_lines.append(number)
    return sections


def choose_section(sections: list[FirstSteps], base: Path) -> FirstSteps:
    labeled = [(section, section.authority()) for section in sections]
    current = [section for section, authority in labeled if authority == "current"]
    eligible = [section for section, authority in labeled if authority != "historical"]
    if not eligible:
        raise ValueError("Could not find an eligible First Steps section in the handoff.")
    candidates = current or eligible
    if not current and len(candidates) > 1:
        dates = [(section, section.heading_date()) for section in candidates]
        if all(day is not None for _, day in dates):
            newest = max(day for _, day in dates)
            candidates = [section for section, day in dates if day == newest]
    # A duplicate list is harmless when every winning section requires the same
    # files in the same order. A malformed list is never equivalent by omission.
    identities = {tuple(required_paths(section.paths, base)) for section in candidates}
    if len(identities) > 1 or (len(candidates) > 1 and any(s.unreadable_lines for s in candidates)):
        lines = ", ".join(str(section.line) for section in candidates)
        raise ValueError(
            f"Ambiguous First Steps sections at lines {lines}. "
            "Mark one [current] or select the verified paths explicitly with --required-list."
        )
    return candidates[0]


def derive_required_from_firststeps(handoff_path: Path) -> list[str]:
    sections = firststeps_sections(handoff_path.read_text(encoding="utf-8"))
    chosen = choose_section(sections, handoff_path.parent)
    if chosen.unreadable_lines:
        lines = ", ".join(map(str, chosen.unreadable_lines))
        raise ValueError(f"Could not read a local file path from First Steps at line(s) {lines}.")
    return chosen.paths


def resolve_required(args: argparse.Namespace, bundle: Path) -> tuple[Path, dict[str, str]]:
    base = bundle
    if args.required_from_firststeps is not None:
        handoff = Path(os.path.abspath(Path(args.required_from_firststeps).expanduser()))
        base = handoff.parent
        paths = derive_required_from_firststeps(handoff)
    elif args.required_list is not None:
        base = Path.cwd()
        paths = [path.strip() for path in args.required_list.split(",") if path.strip()]
        for path in paths:
            validate_path(path)
    else:
        paths = REQUIRED_FILES
    if not paths:
        raise ValueError("No required file paths were selected.")
    return base, required_paths(paths, base)


def main() -> int:
    args = parse_args()
    bundle = Path(os.path.abspath(Path(args.bundle_dir).expanduser()))
    try:
        base, required = resolve_required(args, bundle)
    except (OSError, ValueError) as error:
        print(f"Status: FAIL\n- {error}", file=sys.stderr if args.list_required else sys.stdout)
        return 1
    if args.list_required:
        print(*required.values(), sep="\n")
        return 0

    receipt_path = Path(args.receipt).expanduser() if args.receipt else bundle / "read-receipt.md"
    print("## Read Gate Preflight")
    print("Receipt: stdin" if args.receipt == "-" else f"Receipt: {receipt_path}")
    print(f"Required ({len(required)}): {', '.join(required.values())}")
    try:
        receipt = sys.stdin.read() if args.receipt == "-" else receipt_path.read_text(encoding="utf-8")
    except (OSError, ValueError) as error:
        print(f"Status: FAIL\n- Could not read the receipt: {error}")
        return 1
    found: dict[str, list[tuple[bool, str]]] = {}
    for _, line in markdown_lines(receipt):
        match = RECEIPT_ITEM.match(line)
        if not match:
            continue
        try:
            path, takeaway = read_path(match["body"])
        except ValueError:
            continue
        key = path_key(path, base)
        if key in required:
            checked = match["check"].lower() == "x"
            found.setdefault(key, []).append((checked, takeaway.lstrip("-—–: ")))

    failures: list[str] = []

    for key, filename in required.items():
        rows = found.get(key, [])
        if not rows:
            failures.append(f"- [ ] {filename} entry is missing")
            continue
        if any(not checked for checked, _ in rows):
            failures.append(f"- [ ] {filename} is not checked")
        if any(not takeaway_is_valid(takeaway) for _, takeaway in rows):
            failures.append(f"- [ ] {filename} takeaway is empty or placeholder")

    if failures:
        print("Status: FAIL")
        for item in failures:
            print(item)
        print("- Do not proceed.")
        print("- Use ask-question if required context is missing/ambiguous.")
        return 1

    print("Status: PASS")
    for filename in required.values():
        print(f"- [x] {filename} takeaway present")
    print("Read gate complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
