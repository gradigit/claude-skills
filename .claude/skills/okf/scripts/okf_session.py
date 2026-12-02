#!/usr/bin/env python3
"""okf_session.py — find and render agent session transcripts for `/okf distill`.

Stdlib only (Python 3.9+; 3.14+ also reads Codex's compressed .zst rollouts). Reads Claude Code transcripts
(~/.claude/projects/<slug>/<session-id>.jsonl) and Codex rollouts (thread index ~/.codex/state_5.sqlite when
readable, plus ~/.codex/sessions/** and archived_sessions/**; a long Codex thread spans several rollout files,
all rendered in order). It never writes inside the repository: a transcript copied into the repo is a privacy
leak and noise every later grep would hit. Renders go to a private (0700) temp dir as 0600 files; `clean`
removes them.

usage:
  okf_session.py list   [--repo DIR] [--all] [--limit N]
      sessions whose working directory is inside the repo (or in a Codex worktree of it), newest first,
      marked `distilled` when the wiki's log.md names the session id, or `distilled to <ts> + newer turns`
      when the log line says `through <ts>` and the session has turns after that.
  okf_session.py render <id | id-prefix | current | latest | path.jsonl> [--repo DIR] [--out DIR]
                        [--split-tokens N] [--since ISO-TIMESTAMP] [--brief | --conversation]
      writes numbered markdown (user and assistant text whole, tool calls and results truncated, text the
      agent runtime injected labelled `injected:<tag>`), split into parts of about N tokens (default
      100000), and prints a JSON summary with the part paths and `ended` (use it as the log's `through`).
      For sessions whose full render runs to many parts: --brief drops tool output, turns each run of tool calls
      into one line of counts and clips Codex progress notes ("commentary") to 300 characters; --conversation
      keeps only user turns and final assistant text. Turn numbers are the full render's in every mode.
  okf_session.py clean  [<session-id> | --all] [--out DIR]
      deletes renders made by this script.
"""
import json, os, re, sqlite3, stat, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

TOOL_IN, TOOL_OUT, INJECTED = 600, 800, 300
BRIEF_PROGRESS = 300  # --brief: tool runs as counts, no tool output, Codex progress notes clipped
HOME = Path(os.environ.get("HOME", str(Path.home())))
CLAUDE_DIR = Path(os.environ.get("CLAUDE_CONFIG_DIR", str(HOME / ".claude"))) / "projects"
CODEX_DIR = Path(os.environ.get("CODEX_HOME", str(HOME / ".codex")))
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
# Codex wraps runtime-injected context in a leading <tag>; these carry the user's own words
USER_TAGS = ("send_user_message_question_reply",)
SKIP_TAGS = ("environment_context", "user_instructions")
HEADER = "# Session transcript\n"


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


_common = {}


def common_dir(d):
    if d not in _common:
        _common[d] = None
        if os.path.isdir(d):
            try:
                r = subprocess.run(["git", "-C", d, "rev-parse", "--git-common-dir"],
                                   capture_output=True, text=True, timeout=10)
                if r.returncode == 0 and r.stdout.strip():  # relative to d on older git
                    _common[d] = os.path.realpath(os.path.join(d, r.stdout.strip()))
            except (OSError, subprocess.SubprocessError):
                pass
    return _common[d]


def belongs(cwd, root):
    """cwd is inside the repo, or a Codex worktree that shares the repo's git directory."""
    if not cwd:
        return False
    if inside(cwd, root):
        return True
    if "/.codex/worktrees/" in cwd.replace(os.sep, "/"):
        rc = common_dir(str(root))
        return rc is not None and common_dir(cwd) == rc
    return False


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


def current_ids():
    # Claude Code exports CLAUDE_CODE_SESSION_ID to tool shells; Codex (0.172) carries CODEX_THREAD_ID /
    # CODEX_SESSION_ID. A Codex process started from a Claude shell inherits the Claude id, so both can be set.
    return [os.environ[k] for k in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "CODEX_SESSION_ID") if os.environ.get(k)]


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
                    if o.get("type") == "user" and not (o.get("isSidechain") or o.get("isMeta") or o.get("isCompactSummary")):
                        c = (o.get("message") or {}).get("content")
                        if isinstance(c, str) and c.strip() and not c.startswith("<"):
                            users += 1
                            first = first or c
            if cwd and inside(cwd, root):
                st = f.stat()
                out.append({"agent": "claude-code", "id": f.stem, "paths": [str(f)], "cwd": cwd, "user_turns": users,
                            "updated": iso(st.st_mtime), "bytes": st.st_size, "first": first})
    return out


def _rollout_files():
    """thread id -> its rollout files, oldest segment first (file name order = segment start time)."""
    by = {}
    for base in (CODEX_DIR / "sessions", CODEX_DIR / "archived_sessions"):
        if base.is_dir():
            for f in base.rglob("rollout-*.jsonl*"):
                m = re.search(r"rollout-[0-9T:-]+-(" + UUID + ")", f.name)
                if m:
                    by.setdefault(m.group(1), []).append(f)
    for tid in by:
        by[tid].sort(key=lambda f: f.name)
    return by


def _is_subagent(*vals):
    return any("subagent" in (v if isinstance(v, str) else json.dumps(v or "")) for v in vals)


def _codex_sessions(root):
    out, seen = [], set()
    files = _rollout_files()
    db = CODEX_DIR / "state_5.sqlite"
    rows = []
    if db.is_file():
        for q in ("select id, rollout_path, cwd, updated_at, first_user_message, source, thread_source from threads",
                  "select id, rollout_path, cwd, updated_at, first_user_message, source, '' from threads"):
            try:
                con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
                rows = con.execute(q).fetchall()
                con.close()
                break
            except sqlite3.Error:
                rows = []
    for tid, rp, cwd, upd, first, source, tsrc in rows:
        if _is_subagent(source, tsrc) or not belongs(cwd, root):
            continue
        seen.add(tid)
        segs = files.get(tid) or []
        if not segs:  # index points somewhere the scan did not reach
            p = Path(rp or "")
            segs = [a for a in (p, Path(str(p) + ".zst")) if a.is_file()][:1]
        out.append({"agent": "codex", "id": tid, "paths": [str(s) for s in segs], "cwd": cwd, "user_turns": None,
                    "updated": iso(upd), "bytes": sum(s.stat().st_size for s in segs), "first": first or ""})
    for tid, segs in files.items():  # threads the index does not know (or no readable index)
        if tid in seen:
            continue
        fh = open_text(segs[0])
        if fh is None:
            continue
        with fh:
            try:
                o = json.loads(fh.readline())
            except ValueError:
                continue
        p = o.get("payload") or {}
        if o.get("type") != "session_meta" or not belongs(p.get("cwd"), root):
            continue
        if _is_subagent(p.get("source"), p.get("thread_source")):
            continue
        out.append({"agent": "codex", "id": tid, "paths": [str(s) for s in segs], "cwd": p["cwd"], "user_turns": None,
                    "updated": iso(max(s.stat().st_mtime for s in segs)), "bytes": sum(s.stat().st_size for s in segs),
                    "first": ""})
    return out


def sessions(root):
    s = _claude_sessions(root) + _codex_sessions(root)
    s.sort(key=lambda x: x["updated"] or "", reverse=True)
    return s


def wiki_log(root):
    cfg = root / ".okf" / "config.json"
    wiki = None
    try:
        wiki = json.loads(cfg.read_text()).get("wikiDir")
    except (OSError, ValueError):
        pass
    for c in ([wiki] if wiki else []) + ["wiki", "docs/llm-wiki", "docs/wiki", "llm-wiki", "openwiki"]:
        try:
            return (root / c / "log.md").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return ""


# ── rendering ─────────────────────────────────────────────────────────────

def clip(s, n):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f" …[{len(s) - n} chars cut]"


def _text(c):
    if isinstance(c, str):
        return c
    return "\n".join(b.get("text", "") for b in c or [] if isinstance(b, dict) and b.get("type") in (None, "text", "input_text"))


def render(paths, mode="full"):
    """Turns as (role, text, timestamp, number). Numbers come from the full render in every mode, so a citation
    `turns [n]` means the same turn whichever view was read."""
    tin, tout = TOOL_IN, TOOL_OUT
    turns, meta = [], {"first": None, "last": None, "cwd": None, "agent": None}
    seen, queued, user_texts = set(), [], set()

    def add(role, text, ts, dedupe=True):
        if not (text and text.strip()):
            return
        key = (role, text.strip(), ts)
        if dedupe and key in seen:  # a later Codex segment can repeat records of the previous one
            return
        seen.add(key)
        turns.append([role, text.strip(), ts])
        if ts:
            meta["first"] = min(meta["first"] or ts, ts)
            meta["last"] = max(meta["last"] or ts, ts)

    for k, path in enumerate(paths, 1):
        fh = open_text(path)
        if fh is None:
            raise SystemExit(f"okf-session: cannot read {path} (a .zst rollout needs Python 3.14+, e.g. `uv run --no-project python3`)")
        if len(paths) > 1:
            turns.append(["segment", f"rollout file {k} of {len(paths)}: {Path(path).name}", None])
        with fh:
            for line in fh:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(o, dict) or o.get("isSidechain") or o.get("isMeta"):
                    continue
                ts = o.get("timestamp")
                a = o.get("attachment")
                if o.get("type") == "attachment" and isinstance(a, dict) and a.get("type") == "queued_command":
                    kind = (a.get("origin") or {}).get("kind")
                    txt = _text(a.get("prompt"))
                    if kind == "human":  # typed while Claude Code was busy; kept unless it also arrives as a user message
                        n0 = len(turns); add("user", txt, ts, dedupe=False)
                        if len(turns) > n0:
                            queued.append(n0)
                    elif kind == "peer":
                        add("peer-message", clip(txt, INJECTED), ts)
                    continue
                if o.get("type") in ("user", "assistant") and isinstance(o.get("message"), dict):  # Claude Code
                    meta["agent"] = meta["agent"] or "Claude Code"
                    meta["cwd"] = meta["cwd"] or o.get("cwd")
                    m = o["message"]
                    c = m.get("content")
                    if o.get("isCompactSummary"):  # Claude Code's own compaction summary, not the user's words
                        add("compaction-summary", clip(_text(c), 4000), ts)
                        continue
                    if isinstance(c, str):
                        if not c.startswith("<") or "<command-args>" in c or c.startswith("<pasted"):
                            add(m.get("role", o["type"]), c, ts)
                            if o["type"] == "user":
                                user_texts.add(c.strip())
                        continue
                    for b in c or []:
                        if not isinstance(b, dict):
                            continue
                        t = b.get("type")
                        if t == "text":
                            if not b.get("text", "").startswith("<system-reminder>"):
                                add(m.get("role", o["type"]), b["text"], ts)
                                if o["type"] == "user":
                                    user_texts.add(b["text"].strip())
                        elif t == "tool_use":
                            add("tool-call", f"{b.get('name')}: {clip(b.get('input'), tin)}", ts)
                        elif t == "tool_result":
                            r = b.get("content")
                            if isinstance(r, list):
                                r = "\n".join(x.get("text", "") for x in r if isinstance(x, dict))
                            add("tool-result", clip(r or "", tout), ts)
                    continue
                p = o.get("payload") or {}  # Codex
                if o.get("type") == "session_meta":
                    meta["agent"], meta["cwd"] = "Codex", meta["cwd"] or p.get("cwd")
                elif o.get("type") == "response_item":
                    pt = p.get("type")
                    if pt == "message":
                        txt = "\n".join(x.get("text", "") for x in p.get("content", []) if isinstance(x, dict))
                        role = p.get("role")
                        if role == "user":
                            s = txt.lstrip()
                            if s.startswith("# AGENTS.md"):
                                continue
                            m = re.match(r"<([A-Za-z_][\w-]*)", s)
                            if m and m.group(1) in SKIP_TAGS:
                                continue
                            if m and m.group(1) not in USER_TAGS:  # runtime-injected: skills, notifications, context
                                add(f"injected:{m.group(1)}", clip(s, INJECTED), ts)
                                continue
                        if role == "assistant" and p.get("phase") == "commentary":  # Codex progress notes
                            add("assistant-progress", txt, ts)
                        elif role in ("user", "assistant"):
                            add(role, txt, ts)
                    elif pt in ("function_call", "custom_tool_call", "local_shell_call"):
                        add("tool-call", f"{p.get('name', pt)}: {clip(p.get('arguments') or p.get('input') or p.get('action'), tin)}", ts)
                    elif pt in ("function_call_output", "custom_tool_call_output"):
                        add("tool-result", clip(p.get("output", ""), tout), ts)
    drop = {i for i in queued if i < len(turns) and turns[i][1] in user_texts}
    turns = [t for i, t in enumerate(turns) if i not in drop]
    turns = [[r, x, ts, n] for n, (r, x, ts) in enumerate(turns, 1)]
    if mode in ("conversation", "brief"):  # runtime-injected boilerplate repeats every turn: keep its first copy
        seen_inj, kept = set(), []
        for t_ in turns:
            if t_[0].startswith("injected:"):
                if t_[1] in seen_inj:
                    continue
                seen_inj.add(t_[1])
            kept.append(t_)
        turns = kept
    if mode == "conversation":
        turns = [t_ for t_ in turns if t_[0] not in ("tool-call", "tool-result", "assistant-progress")]
    elif mode == "brief":  # tool output dropped; a run of tool calls becomes one line of counts
        merged, run = [], []

        def flush():
            if run:
                names = {}
                for r in run:
                    k = r[1].split(":", 1)[0]
                    names[k] = names.get(k, 0) + 1
                merged.append(["tools", f"{len(run)} call(s): " + ", ".join(f"{k} ×{v}" for k, v in names.items()),
                               run[0][2], run[0][3]])
                run.clear()
        for t_ in turns:
            if t_[0] == "tool-call":
                run.append(t_)
            elif t_[0] != "tool-result":
                flush()
                if t_[0] == "assistant-progress":
                    t_ = [t_[0], clip(t_[1], BRIEF_PROGRESS), t_[2], t_[3]]
                merged.append(t_)
        flush()
        turns = merged
    return [tuple(t) for t in turns], meta


# ── output (private) ──────────────────────────────────────────────────────

def private_dir(d, default):
    """Create d as 0700, or accept it only if it is a real directory owned by this user (no shared /tmp dir)."""
    try:
        os.makedirs(d, mode=0o700)
    except FileExistsError:
        pass
    st = os.lstat(d)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise SystemExit(f"okf-session: {d} is not a plain directory; refusing to write transcripts there")
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise SystemExit(f"okf-session: {d} belongs to another user; refusing to write transcripts there")
    if default:
        os.chmod(d, 0o700)


def write_private(p, text):
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(p, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(p, 0o600)


def default_out():
    uid = os.getuid() if hasattr(os, "getuid") else os.environ.get("USERNAME", "user")
    return Path(tempfile.gettempdir()) / f"okf-distill-{uid}"


def resolve(arg, root):
    if arg.endswith((".jsonl", ".zst")) and Path(arg).expanduser().is_file():
        p = Path(arg).expanduser()
        m = re.search(UUID, p.name)
        return [str(p)], (m.group(0) if m else p.stem)
    found = sessions(root)
    if arg == "current":
        ids = current_ids()
        if not ids:
            if not found:
                raise SystemExit("okf-session: no sessions found for this repo")
            print(f"okf-session: no session id in the environment; 'current' guessed as the newest session, "
                  f"{found[0]['agent']} {found[0]['id']}", file=sys.stderr)
            return found[0]["paths"], found[0]["id"]
        hit = [s for s in found if s["id"] in ids]
        if len(hit) > 1:
            raise SystemExit("okf-session: ambiguous 'current' (" + ", ".join(f"{s['agent']} {s['id']}" for s in hit)
                             + "); pass the id")
        if not hit:
            raise SystemExit("okf-session: current session not found among this repo's sessions; pass an id or a path")
        return hit[0]["paths"], hit[0]["id"]
    if arg == "latest":
        if not found:
            raise SystemExit("okf-session: no sessions found for this repo")
        return found[0]["paths"], found[0]["id"]
    hit = [s for s in found if s["id"].startswith(arg)]
    if len(hit) != 1:
        raise SystemExit(f"okf-session: {len(hit)} sessions match '{arg}'; run `list` and pass a longer id or a path")
    return hit[0]["paths"], hit[0]["id"]


def _opts(args, spec):
    got, rest, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a in spec:
            if spec[a]:
                if i + 1 >= len(args):
                    raise SystemExit(f"okf-session: {a} needs a value")
                got[a] = args[i + 1]; i += 2
            else:
                got[a] = True; i += 1
            continue
        rest.append(a); i += 1
    return got, rest


def cmd_render(args, root):
    o, rest = _opts(args, {"--out": True, "--split-tokens": True, "--repo": True, "--since": True, "--brief": False,
                           "--conversation": False})
    mode = "conversation" if "--conversation" in o else "brief" if "--brief" in o else "full"
    target = rest[0] if rest else None
    if not target:
        raise SystemExit("usage: okf_session.py render <id|current|latest|path.jsonl> [--out DIR] [--split-tokens N] [--since TS]")
    try:
        split = max(5000, int(o.get("--split-tokens", 100000)))
    except ValueError:
        raise SystemExit("okf-session: --split-tokens takes a number")
    out_dir = Path(o["--out"]).expanduser() if "--out" in o else default_out()
    if inside(out_dir, root):
        raise SystemExit("okf-session: refusing to write a transcript inside the repository; choose an --out outside it")
    paths, sid = resolve(target, root)
    turns, meta = render(paths, mode)
    since = o.get("--since")
    if since:
        turns = [t for t in turns if t[2] and t[2] > since]
    private_dir(str(out_dir), "--out" not in o)
    if "--out" in o and hasattr(os, "getuid") and os.stat(out_dir).st_mode & 0o077:
        print(f"okf-session: warning: {out_dir} is readable by other users; the transcript files are 0600, but "
              f"prefer a private directory (chmod 700)", file=sys.stderr)
    head = (f"{HEADER}\nagent: {meta['agent']}\nsession: {sid}\nworking directory: {meta['cwd']}\n"
            f"started: {meta['first']}\nended: {meta['last']}\nturns: {len(turns)}\n"
            + ({"brief": "mode: brief (tool output dropped, tool runs as counts, Codex progress notes clipped)\n",
                "conversation": "mode: conversation (user turns and final assistant text only; no tools, no progress notes)\n"}.get(mode, ""))
            + (f"only turns after: {since}\n" if since else ""))
    blocks = [f"## [{n}] {role} ({(ts or '')[:16]})\n\n{text}\n" for role, text, ts, n in turns]
    parts, cur, size = [], [], 0
    for b in blocks:
        if cur and size + len(b) // 4 > split:
            parts.append(cur); cur, size = [], 0
        cur.append(b); size += len(b) // 4
    if cur or not parts:
        parts.append(cur)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", sid) + ("" if mode == "full" else "." + mode)
    _remove(out_dir, safe)  # this mode's earlier render of the session; other modes' files stay for searching
    out = []
    for k, chunk in enumerate(parts, 1):
        p = out_dir / (f"{safe}.md" if len(parts) == 1 else f"{safe}.part{k}of{len(parts)}.md")
        write_private(str(p), head + (f"part: {k} of {len(parts)}\n" if len(parts) > 1 else "") + "\n" + "\n".join(chunk))
        out.append(str(p))
    chars = sum(len(t[1]) for t in turns)
    print(json.dumps({"session": sid, "agent": meta["agent"], "cwd": meta["cwd"], "started": meta["first"],
                      "ended": meta["last"], "since": since, "mode": mode, "turns": len(turns),
                      "user_turns": sum(t[0] == "user" for t in turns), "approx_tokens": chars // 4,
                      "rollout_files": len(paths), "parts": out}, indent=1))


def _remove(out_dir, safe=None):
    n = 0
    pats = [safe + ".md", safe + ".part*of*.md"] if safe else ["*.md"]
    for pat in pats:
        for f in out_dir.glob(pat):
            try:
                with open(f, encoding="utf-8", errors="replace") as h:
                    if h.readline() != HEADER:
                        continue  # not ours
                f.unlink(); n += 1
            except OSError:
                pass
    return n


def cmd_clean(args, root):
    o, rest = _opts(args, {"--out": True, "--repo": True, "--all": False})
    out_dir = Path(o["--out"]).expanduser() if "--out" in o else default_out()
    if not out_dir.is_dir():
        print("okf-session: nothing to clean"); return
    if "--all" in o:
        n = _remove(out_dir)
    elif rest:
        s = re.sub(r"[^A-Za-z0-9._-]", "_", rest[0])
        n = sum(_remove(out_dir, s + m) for m in ("", ".brief", ".conversation"))
    else:
        raise SystemExit("usage: okf_session.py clean <session-id> | --all [--out DIR]")
    if "--out" not in o:
        try:
            out_dir.rmdir()
        except OSError:
            pass
    print(f"okf-session: removed {n} rendered file(s) from {out_dir}")


def distill_state(s, log):
    """'' | 'distilled' | 'distilled to <ts> + newer turns' from log lines naming the session id."""
    lines = [l for l in log.splitlines() if s["id"] in l]
    if not lines:
        return ""
    through = [m.group(1) for l in lines for m in [re.search(r"through\s+(\S+)", l)] if m]
    if not through:
        return "distilled"
    last = max(through).rstrip(".,;)")
    try:
        _, meta = render(s["paths"])
    except SystemExit:
        return "distilled"
    return f"distilled to {last[:16]} + newer turns" if meta["last"] and meta["last"] > last else "distilled"


def cmd_list(args, root):
    o, _ = _opts(args, {"--limit": True, "--all": False, "--repo": True})
    limit = 10 ** 9 if "--all" in o else int(o.get("--limit", 20))
    log = wiki_log(root)
    found = sessions(root)
    if not found:
        print(f"okf-session: no Claude Code or Codex sessions found for {root}")
        return
    cur = set(current_ids())
    print(f"{'updated (UTC)':20} {'agent':11} {'session id':38} {'user':>4} {'size':>7}  status")
    for s in found[:limit]:
        status = distill_state(s, log)
        if s["id"] in cur:
            status = (status + " current").strip()
        if len(s["paths"]) > 1:
            status = (status + f" {len(s['paths'])} files").strip()
        ut = "" if s["user_turns"] is None else str(s["user_turns"])
        first = " ".join((s["first"] or "").split())[:60]
        print(f"{(s['updated'] or '')[:19]:20} {s['agent']:11} {s['id']:38} {ut:>4} {s['bytes'] // 1024:>6}K  {status:18} {first}")
    if len(found) > limit:
        print(f"… {len(found) - limit} older; --all lists every one")


def main(argv):
    if not argv or argv[0] == "help" or "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    root = repo_root(argv[argv.index("--repo") + 1] if "--repo" in argv and argv.index("--repo") + 1 < len(argv) else os.getcwd())
    cmds = {"list": cmd_list, "render": cmd_render, "clean": cmd_clean}
    if argv[0] not in cmds:
        print(__doc__)
        return 2
    cmds[argv[0]](argv[1:], root)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
