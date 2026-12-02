#!/usr/bin/env python3
"""okf_session.py — find and render agent session transcripts for `/okf distill`.

Stdlib only. Reads Claude Code transcripts (~/.claude/projects/<slug>/<session-id>.jsonl) and Codex rollouts
(~/.codex/state_5.sqlite thread index when present, else ~/.codex/sessions/**/rollout-*.jsonl[.zst]). It never
writes inside the repository: the rendered transcript goes to a temp dir, because a transcript copied into the
repo is both a privacy leak and noise every later grep would hit.

usage:
  okf_session.py list   [--repo DIR] [--all] [--limit N]
      sessions whose working directory is inside the repo, newest first, marked `distilled` when the wiki's
      log.md already names the session id.
  okf_session.py render <id | id-prefix | current | latest | path.jsonl> [--repo DIR] [--out DIR]
                        [--split-tokens N]
      writes numbered markdown (user and assistant text whole, tool calls and results truncated), split into
      parts of about N tokens (default 100000), and prints a JSON summary with the part paths.
"""
import json, os, re, sqlite3, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

TOOL_IN, TOOL_OUT = 600, 800
HOME = Path(os.environ.get("HOME", str(Path.home())))
CLAUDE_DIR = Path(os.environ.get("CLAUDE_CONFIG_DIR", str(HOME / ".claude"))) / "projects"
CODEX_DIR = Path(os.environ.get("CODEX_HOME", str(HOME / ".codex")))


def repo_root(start):
    try:
        out = subprocess.run(["git", "-C", str(start), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip()).resolve()
    except OSError:
        pass
    return Path(start).resolve()


def inside(path, root):
    try:
        p, r = os.path.realpath(str(path)), os.path.realpath(str(root))
    except (OSError, TypeError):
        return False
    return p == r or p.startswith(r.rstrip(os.sep) + os.sep)


def open_text(path):
    if str(path).endswith(".zst"):
        try:
            from compression import zstd  # Python 3.14+
        except ImportError:
            return None
        return zstd.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, encoding="utf-8", errors="replace")


def iso(ts):
    if isinstance(ts, (int, float)):
        ts = ts / 1000 if ts > 1e11 else ts
        return datetime.fromtimestamp(ts, timezone.utc).isoformat()[:19] + "Z"
    return ts


# ── discovery ─────────────────────────────────────────────────────────────

def _claude_sessions(root):
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(root))
    out = []
    if not CLAUDE_DIR.is_dir():
        return out
    for d in CLAUDE_DIR.iterdir():
        if not d.is_dir() or not (d.name == slug or d.name.startswith(slug + "-")):
            continue
        for f in d.glob("*.jsonl"):  # top level only: subagent transcripts live in <session>/subagents/
            cwd, first, users = None, "", 0
            fh = open_text(f)
            if fh is None:
                continue
            with fh:
                for line in fh:
                    if '"cwd"' not in line and '"type":"user"' not in line:
                        continue
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    cwd = cwd or o.get("cwd")
                    if o.get("type") == "user" and not o.get("isSidechain") and not o.get("isMeta"):
                        c = (o.get("message") or {}).get("content")
                        if isinstance(c, str) and c.strip() and not c.startswith("<"):
                            users += 1
                            first = first or c
            if cwd and inside(cwd, root):
                st = f.stat()
                out.append({"agent": "claude-code", "id": f.stem, "path": str(f), "cwd": cwd, "user_turns": users,
                            "updated": iso(st.st_mtime), "bytes": st.st_size, "first": first})
    return out


def _codex_sessions(root):
    out, seen = [], set()
    db = CODEX_DIR / "state_5.sqlite"
    if db.is_file():
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            rows = con.execute("select id, rollout_path, cwd, updated_at, first_user_message, source from threads").fetchall()
            con.close()
        except sqlite3.Error:
            rows = []
        for tid, rp, cwd, upd, first, source in rows:
            if "subagent" in (source or "") or not cwd or not inside(cwd, root):
                continue
            seen.add(tid)
            p = Path(rp or "")
            for alt in (p, Path(str(p) + ".zst"), CODEX_DIR / "archived_sessions" / p.name,
                        CODEX_DIR / "archived_sessions" / (p.name + ".zst")):
                if alt.is_file():  # Codex compresses older rollouts to .zst and moves archived ones
                    p = alt
                    break
            out.append({"agent": "codex", "id": tid, "path": str(p), "cwd": cwd, "user_turns": None,
                        "updated": iso(upd), "bytes": p.stat().st_size if p.is_file() else 0, "first": first or ""})
    for base in (CODEX_DIR / "sessions", CODEX_DIR / "archived_sessions"):
        if not base.is_dir():
            continue
        for f in base.rglob("rollout-*.jsonl*"):
            m = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", f.name)
            if m and m.group(1) in seen:
                continue
            fh = open_text(f)
            if fh is None:
                continue
            with fh:
                try:
                    o = json.loads(fh.readline())
                except ValueError:
                    continue
            p = o.get("payload") or {}
            if o.get("type") != "session_meta" or not p.get("cwd") or not inside(p["cwd"], root):
                continue
            if "subagent" in json.dumps(p.get("source") or ""):
                continue
            st = f.stat()
            out.append({"agent": "codex", "id": p.get("id") or (m.group(1) if m else f.stem), "path": str(f),
                        "cwd": p["cwd"], "user_turns": None, "updated": iso(st.st_mtime), "bytes": st.st_size, "first": ""})
    return out


def sessions(root):
    s = _claude_sessions(root) + _codex_sessions(root)
    s.sort(key=lambda x: x["updated"] or "", reverse=True)
    return s


def wiki_log(root):
    cfg = root / ".okf" / "config.json"
    wiki = "wiki"
    try:
        wiki = json.loads(cfg.read_text()).get("wikiDir", "wiki")
    except (OSError, ValueError):
        for c in ("wiki", "docs/llm-wiki", "docs/wiki", "llm-wiki", "openwiki"):
            if (root / c / "index.md").is_file():
                wiki = c
                break
    try:
        return (root / wiki / "log.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# ── rendering ─────────────────────────────────────────────────────────────

def clip(s, n):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f" …[{len(s) - n} chars cut]"


def render(path):
    turns, meta = [], {"first": None, "last": None, "cwd": None, "agent": None}

    def add(role, text, ts):
        if text and text.strip():
            turns.append((role, text.strip(), ts))
            meta["first"] = meta["first"] or ts
            meta["last"] = ts or meta["last"]

    fh = open_text(path)
    if fh is None:
        raise SystemExit(f"okf-session: cannot read {path} (a .zst rollout needs Python 3.14+)")
    with fh:
        for line in fh:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if not isinstance(o, dict) or o.get("isSidechain") or o.get("isMeta"):
                continue
            ts = o.get("timestamp")
            if o.get("type") in ("user", "assistant") and isinstance(o.get("message"), dict):  # Claude Code
                meta["agent"] = meta["agent"] or "Claude Code"
                meta["cwd"] = meta["cwd"] or o.get("cwd")
                m = o["message"]
                c = m.get("content")
                if isinstance(c, str):
                    if not c.startswith("<") or "<command-args>" in c or c.startswith("<pasted"):
                        add(m.get("role", o["type"]), c, ts)
                    continue
                for b in c or []:
                    if not isinstance(b, dict):
                        continue
                    t = b.get("type")
                    if t == "text":
                        if not b.get("text", "").startswith("<system-reminder>"):
                            add(m.get("role", o["type"]), b["text"], ts)
                    elif t == "tool_use":
                        add("tool-call", f"{b.get('name')}: {clip(b.get('input'), TOOL_IN)}", ts)
                    elif t == "tool_result":
                        r = b.get("content")
                        if isinstance(r, list):
                            r = "\n".join(x.get("text", "") for x in r if isinstance(x, dict))
                        add("tool-result", clip(r or "", TOOL_OUT), ts)
                continue
            p = o.get("payload") or {}  # Codex
            if o.get("type") == "session_meta":
                meta["agent"], meta["cwd"] = "Codex", p.get("cwd")
            elif o.get("type") == "response_item":
                pt = p.get("type")
                if pt == "message":
                    txt = "\n".join(x.get("text", "") for x in p.get("content", []) if isinstance(x, dict))
                    if p.get("role") == "user" and txt.lstrip().startswith(("<environment_context>", "<user_instructions>", "# AGENTS.md")):
                        continue
                    if p.get("role") in ("user", "assistant"):
                        add(p["role"], txt, ts)
                elif pt in ("function_call", "custom_tool_call", "local_shell_call"):
                    add("tool-call", f"{p.get('name', pt)}: {clip(p.get('arguments') or p.get('input') or p.get('action'), TOOL_IN)}", ts)
                elif pt in ("function_call_output", "custom_tool_call_output"):
                    add("tool-result", clip(p.get("output", ""), TOOL_OUT), ts)
    return turns, meta


def resolve(arg, root):
    if arg.endswith((".jsonl", ".zst")) and Path(arg).expanduser().is_file():
        return str(Path(arg).expanduser()), None
    found = sessions(root)
    if arg == "current":
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CODEX_THREAD_ID")
        hit = [s for s in found if s["id"] == sid] if sid else found[:1]
        if not hit:
            raise SystemExit("okf-session: current session not found among this repo's sessions; pass an id or a path")
        return hit[0]["path"], hit[0]["id"]
    if arg == "latest":
        if not found:
            raise SystemExit("okf-session: no sessions found for this repo")
        return found[0]["path"], found[0]["id"]
    hit = [s for s in found if s["id"].startswith(arg)]
    if len(hit) != 1:
        raise SystemExit(f"okf-session: {len(hit)} sessions match '{arg}'; run `list` and pass a longer id or a path")
    return hit[0]["path"], hit[0]["id"]


def cmd_render(args, root):
    out_dir = Path(tempfile.gettempdir()) / "okf-distill"
    split = 100000
    target = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--out":
            out_dir = Path(args[i + 1]).expanduser(); i += 2; continue
        if a == "--split-tokens":
            split = max(5000, int(args[i + 1])); i += 2; continue
        if a == "--repo":
            i += 2; continue
        target = target or a
        i += 1
    if not target:
        raise SystemExit("usage: okf_session.py render <id|current|latest|path.jsonl> [--out DIR] [--split-tokens N]")
    if inside(out_dir, root):
        raise SystemExit("okf-session: refusing to write a transcript inside the repository; choose an --out outside it")
    path, sid = resolve(target, root)
    turns, meta = render(path)
    sid = sid or re.sub(r"\.jsonl(\.zst)?$", "", Path(path).name)
    out_dir.mkdir(parents=True, exist_ok=True)
    head = (f"# Session transcript\n\nagent: {meta['agent']}\nsession: {sid}\nworking directory: {meta['cwd']}\n"
            f"started: {meta['first']}\nended: {meta['last']}\nturns: {len(turns)}\n")
    blocks = [f"## [{n}] {role} ({(ts or '')[:16]})\n\n{text}\n" for n, (role, text, ts) in enumerate(turns, 1)]
    parts, cur, size = [], [], 0
    for b in blocks:
        if cur and size + len(b) // 4 > split:
            parts.append(cur); cur, size = [], 0
        cur.append(b); size += len(b) // 4
    if cur or not parts:
        parts.append(cur)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", sid)
    paths = []
    for k, chunk in enumerate(parts, 1):
        name = f"{safe}.md" if len(parts) == 1 else f"{safe}.part{k}of{len(parts)}.md"
        p = out_dir / name
        p.write_text(head + (f"part: {k} of {len(parts)}\n" if len(parts) > 1 else "") + "\n" + "\n".join(chunk), encoding="utf-8")
        paths.append(str(p))
    chars = sum(len(t[1]) for t in turns)
    print(json.dumps({"session": sid, "agent": meta["agent"], "cwd": meta["cwd"], "started": meta["first"],
                      "ended": meta["last"], "turns": len(turns), "user_turns": sum(t[0] == "user" for t in turns),
                      "approx_tokens": chars // 4, "parts": paths}, indent=1))


def cmd_list(args, root):
    limit = 20
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])
    if "--all" in args:
        limit = 10 ** 9
    log = wiki_log(root)
    found = sessions(root)
    if not found:
        print(f"okf-session: no Claude Code or Codex sessions found for {root}")
        return
    cur = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CODEX_THREAD_ID")
    print(f"{'updated (UTC)':20} {'agent':11} {'session id':38} {'user':>4} {'size':>7}  status")
    for s in found[:limit]:
        status = "distilled" if s["id"] in log else ""
        if s["id"] == cur:
            status = (status + " current").strip()
        ut = "" if s["user_turns"] is None else str(s["user_turns"])
        first = " ".join((s["first"] or "").split())[:60]
        print(f"{(s['updated'] or '')[:19]:20} {s['agent']:11} {s['id']:38} {ut:>4} {s['bytes'] // 1024:>6}K  {status:18} {first}")
    if len(found) > limit:
        print(f"… {len(found) - limit} older; --all lists every one")


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    root = repo_root(argv[argv.index("--repo") + 1] if "--repo" in argv else os.getcwd())
    if argv[0] == "list":
        cmd_list(argv[1:], root)
    elif argv[0] == "render":
        cmd_render(argv[1:], root)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
