#!/usr/bin/env python3
"""Run the upstream OKF v0.3 validator over this repo's wiki (part of `/okf audit`).

The validator is Google's reference checker (open-knowledge-format/open-knowledge-format,
skills/okf-generate/scripts/validate.py). It needs PyYAML, which the okf lint deliberately does not, so it
lives outside `.okf/` and is never copied into a repo. This wrapper finds it, picks an interpreter that has
PyYAML (this one, or `uv run --with pyyaml`), runs it on the wiki dir, and passes its result through.

usage: okf_validate.py [--wiki DIR] [--validator PATH] [--runner auto|python|uv] [--strict] [--json]

Exit codes: 0 conformant · 1 the validator reported errors (or warnings with --strict) · 2 not run
(validator or PyYAML missing; the message says how to install it — nothing is fetched automatically).
Validator lookup order: --validator, $OKF_VALIDATOR, ~/.cache/okf/open-knowledge-format/... (a git clone).
"""
import argparse, importlib.util, json, os, shutil, subprocess, sys

REPO_URL = "https://github.com/open-knowledge-format/open-knowledge-format"
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "okf", "open-knowledge-format")
REL = os.path.join("skills", "okf-generate", "scripts", "validate.py")
WIKI_CANDIDATES = ["wiki", "docs/llm-wiki", "docs/wiki", "llm-wiki", "openwiki"]


def find_wiki(arg):
    if arg:
        return arg
    try:
        with open(os.path.join(".okf", "config.json")) as f:
            w = json.load(f).get("wikiDir")
        if w:
            return w
    except (OSError, ValueError):
        pass
    for c in WIKI_CANDIDATES:
        if os.path.isfile(os.path.join(c, "index.md")):
            return c
    return None


def find_validator(arg):
    for p in (arg, os.environ.get("OKF_VALIDATOR"), os.path.join(CACHE, REL)):
        if p and os.path.isfile(os.path.expanduser(p)):
            return os.path.abspath(os.path.expanduser(p))
    return None


def validator_rev(path):
    root = path
    for _ in range(4):
        root = os.path.dirname(root)
    try:
        r = subprocess.run(["git", "-C", root, "log", "-1", "--format=%h %cs"], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _imports_yaml(cmd):
    # check with the exact interpreter and flags the validator will run under: `-I` ignores the user site and
    # PYTHONPATH, so a PyYAML found there by this process is not visible to the validator
    try:
        return subprocess.run(cmd + ["-c", "import yaml"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def runner_cmd(mode):
    if mode == "python" or (mode == "auto" and importlib.util.find_spec("yaml") is not None
                            and _imports_yaml([sys.executable, "-I"])):
        return [sys.executable, "-I"]
    if mode in ("uv", "auto") and shutil.which("uv"):
        return ["uv", "run", "--no-project", "--with", "pyyaml", "python3", "-I"]
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the upstream OKF v0.3 validator over this repo's wiki.")
    ap.add_argument("--wiki")
    ap.add_argument("--validator")
    ap.add_argument("--runner", choices=["auto", "python", "uv"], default="auto")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    wiki = find_wiki(a.wiki)
    if not wiki or not os.path.isdir(wiki):
        print("okf-validate: NOT RUN - no wiki dir found (pass --wiki, or run from the repo root)")
        return 2
    val = find_validator(a.validator)
    if not val:
        print("okf-validate: NOT RUN - the OKF validator is not installed. It is optional; to install it once "
              "(network):\n  git clone --depth 1 %s %s\nor point $OKF_VALIDATOR at an existing %s" % (REPO_URL, CACHE, REL))
        return 2
    cmd = runner_cmd(a.runner)
    if not cmd:
        print("okf-validate: NOT RUN - the validator needs PyYAML: install uv, or run this script with a python3 "
              "that has PyYAML")
        return 2
    cmd = cmd + [val, wiki] + (["--strict"] if a.strict else []) + (["--json"] if a.json else [])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as e:
        print("okf-validate: NOT RUN - %s" % e)
        return 2
    out = (r.stdout or "") + (r.stderr or "")
    sys.stdout.write(out if out.endswith("\n") or not out else out + "\n")
    if r.returncode not in (0, 1):
        print("okf-validate: NOT RUN - validator exited %d" % r.returncode)
        return 2
    if "Traceback (most recent call last)" in out:  # a crash also exits 1; it is not a verdict on the wiki
        print("okf-validate: NOT RUN - the validator crashed (see the traceback above; a missing PyYAML is the usual cause)")
        return 2
    rev = validator_rev(val)
    print("okf-validate: %s (validator %s%s, wiki %s)" % (
        "CONFORMANT" if r.returncode == 0 else "NOT CONFORMANT", val, " @ " + rev if rev else "", wiki))
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
