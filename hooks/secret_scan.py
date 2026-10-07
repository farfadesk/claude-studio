#!/usr/bin/env python3
"""Deterministic secret scanner used by the studio guard.

Library: scan_text(), scan_diff(), scan_git() return findings.
CLI:     secret_scan.py [--staged | --worktree | --unpushed] [--json] [repo]   (exit 3 if findings)

Findings never contain the secret itself, only a masked preview.
A line containing one of ALLOW_MARKERS is skipped (for test fixtures and
documented false positives).
"""

import base64
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

ALLOW_MARKERS = ("studio:allow-secret", "gitleaks:allow", "pragma: allowlist secret")
MAX_DIFF_BYTES = 5_000_000
MAX_FILE_BYTES = 1_000_000

# Files designed to ship with the app whose "API keys" are public identifiers.
PUBLIC_CONFIG_FILES = {"google-services.json", "GoogleService-Info.plist"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "Cargo.lock",
              "poetry.lock", "Pipfile.lock", "go.sum", "composer.lock", "Gemfile.lock"}

RULES = [
    ("private-key", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY(?: BLOCK)?-----")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("aws-secret-key", re.compile(r"(?i)aws_?secret_?access_?key\s*[=:]\s*[\"']?[A-Za-z0-9/+=]{40}")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("github-fine-grained-token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b")),
    ("gitlab-token", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}\b")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("openai-key", re.compile(r"\bsk-(?:proj|svcacct|admin)-[A-Za-z0-9_\-]{20,}|\bsk-[A-Za-z0-9]{20,}T3BlbkFJ[A-Za-z0-9]{20,}")),
    ("stripe-key", re.compile(r"\b(?:sk|rk)_(?:live|test)_[0-9a-zA-Z]{16,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[0-9A-Za-z\-]{10,}")),
    ("slack-webhook", re.compile(r"https://hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+")),
    ("discord-webhook", re.compile(r"https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w\-]+")),
    ("sendgrid-key", re.compile(r"\bSG\.[\w\-]{22}\.[\w\-]{43}\b")),
    ("npm-token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("huggingface-token", re.compile(r"\bhf_[A-Za-z0-9]{34,}\b")),
]

JWT = re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.(eyJ[A-Za-z0-9_\-]{10,})\.[A-Za-z0-9_\-]{10,}")
DB_URL = re.compile(r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?)://"
                    r"([^:\s/@]+):([^@\s/]+)@([^/\s:?]+)")
GENERIC = re.compile(
    r"(?i)([a-z0-9_.\-]*(?:api[_\-]?key|secret|token|passwd|password|pwd|credential|private[_\-]?key)"
    r"[a-z0-9_.\-]*)[\"']?\s*[:=]\s*[\"']([^\"'\s]{16,})[\"']")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "host.docker.internal", "db", "postgres",
               "mysql", "redis", "mongo", "rabbitmq"}
PLACEHOLDER_HINTS = ("example", "placeholder", "your", "xxxx", "changeme", "change_me", "dummy",
                     "sample", "redacted", "****", "<", ">", "${", "{{", "process.env",
                     "os.environ", "import.meta.env", "getenv")


def entropy(s):
    counts = Counter(s)
    return -sum(c / len(s) * math.log2(c / len(s)) for c in counts.values())


def is_placeholder(value):
    v = value.lower()
    return any(h in v for h in PLACEHOLDER_HINTS) or len(set(v)) <= 3


def mask(value):
    value = value.strip()
    return "%s… (%d car.)" % (value[:4], len(value))


def _jwt_is_secret(payload_b64):
    try:
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = base64.urlsafe_b64decode(padded).decode("utf-8", "replace")
    except (ValueError, UnicodeDecodeError):
        return False
    return "service_role" in payload  # Supabase service keys; anon keys are public by design


def scan_line(line, path=""):
    """Return [(rule, masked)] for one line of text."""
    if any(m in line for m in ALLOW_MARKERS):
        return []
    base = os.path.basename(path)
    hits = []
    for rule, rx in RULES:
        if rule == "google-api-key" and base in PUBLIC_CONFIG_FILES:
            continue
        for m in rx.finditer(line):
            hits.append((rule, mask(m.group(0))))
    for m in JWT.finditer(line):
        if _jwt_is_secret(m.group(1)):
            hits.append(("supabase-service-role-key", mask(m.group(0))))
    for m in DB_URL.finditer(line):
        password, host = m.group(2), m.group(3).lower()
        if host not in LOCAL_HOSTS and not is_placeholder(password) and password.lower() not in (
                "password", "pass", "root", "postgres", "admin", "secret"):
            hits.append(("database-url-password", mask(password)))
    if not hits:  # generic rule only when nothing specific matched
        for m in GENERIC.finditer(line):
            value = m.group(2)
            if not is_placeholder(value) and entropy(value) >= 3.5:
                hits.append(("generic-secret (%s)" % m.group(1)[:30], mask(value)))
    return hits


def _skip_path(path):
    base = os.path.basename(path)
    return base in SKIP_FILES or base.endswith((".min.js", ".map", ".svg", ".lock"))


def scan_text(text, path=""):
    if _skip_path(path):
        return []
    findings = []
    for n, line in enumerate(text.splitlines(), 1):
        for rule, masked in scan_line(line, path):
            findings.append({"rule": rule, "path": path, "line": n, "preview": masked})
    return findings


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def scan_diff(diff):
    """Scan only the added lines of a unified diff."""
    findings, path, line_no = [], "", 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            target = raw[4:].strip()
            path = "" if target == "/dev/null" else re.sub(r"^b/", "", target)
            continue
        m = HUNK.match(raw)
        if m:
            line_no = int(m.group(1))
            continue
        if raw.startswith("+") and not _skip_path(path):
            for rule, masked in scan_line(raw[1:], path):
                findings.append({"rule": rule, "path": path, "line": line_no, "preview": masked})
            line_no += 1
        elif raw.startswith(" "):
            line_no += 1
    return findings


def _git(args, cwd):
    try:  # a missing cwd (git -C on a path that doesn't exist) is "not a repo", not a crash
        res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if res.returncode != 0:
        return None
    return res.stdout[:MAX_DIFF_BYTES].decode("utf-8", "replace")


def is_git_repo(cwd):
    return _git(["rev-parse", "--is-inside-work-tree"], cwd) is not None


# --- optional gitleaks pass (150+ provider rules). The built-in rules above stay the
# baseline so the guard works on machines without gitleaks.
GITLEAKS = shutil.which("gitleaks") or next(
    (p for p in ("/opt/homebrew/bin/gitleaks", "/usr/local/bin/gitleaks") if os.path.exists(p)), None)


def _gitleaks(args, cwd):
    if not GITLEAKS:
        return []
    cmd = [GITLEAKS, *args, "--no-banner", "--redact", "--report-format", "json",
           "--report-path", "-", "--exit-code", "0", "--log-level", "error"]
    try:
        res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)
        return json.loads(res.stdout or "[]") or []
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return []


def _source_line(top, path, line, ref):
    """The line gitleaks flagged, to honour allow markers. ref: None=worktree, ':'=index, sha=commit."""
    try:
        if ref is None:
            with open(os.path.join(top, path), errors="replace") as f:
                text = f.read()
        else:
            text = _git(["show", "%s%s" % (ref if ref == ":" else ref + ":", path)], top) or ""
        return text.splitlines()[line - 1]
    except (OSError, IndexError):
        return ""


def _from_gitleaks(items, top, ref=None, path_map=None):
    out = []
    for it in items:
        path, line, rule = it.get("File", ""), int(it.get("StartLine") or 0), it.get("RuleID", "?")
        if path_map:
            path = path_map.get(path, path)
        else:
            path = os.path.relpath(path, top) if os.path.isabs(path) else path
        if _skip_path(path) or (os.path.basename(path) in PUBLIC_CONFIG_FILES and "gcp" in rule):
            continue
        source = it.get("Commit") or ref
        if any(m in _source_line(top, path, line, source) for m in ALLOW_MARKERS):
            continue
        out.append({"rule": "gitleaks:" + rule, "path": path, "line": line, "preview": "(masqué)"})
    return out


def _gitleaks_untracked(top, rels):
    """Scan untracked files in one gitleaks run, via a temporary copy."""
    if not GITLEAKS or not rels:
        return []
    tmp = tempfile.mkdtemp(prefix="studio-scan-")
    path_map = {}
    try:
        for rel in rels[:500]:
            src, dst = os.path.join(top, rel), os.path.join(tmp, rel)
            try:
                if os.path.getsize(src) > MAX_FILE_BYTES:
                    continue
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)
            except OSError:
                continue
            path_map[dst] = rel
            path_map[os.path.relpath(dst, tmp)] = rel
        return _from_gitleaks(_gitleaks(["dir", tmp], tmp), top, path_map=path_map)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def scan_git(cwd, mode="staged"):
    """mode: staged | worktree (staged + unstaged + untracked) | unpushed (commits not on any remote)."""
    if not is_git_repo(cwd):
        return []
    top = (_git(["rev-parse", "--show-toplevel"], cwd) or cwd).strip()
    findings = _scan_git_builtin(cwd, mode)
    if mode == "staged":
        findings += _from_gitleaks(_gitleaks(["git", "--pre-commit", "--staged", top], top), top, ref=":")
    elif mode == "worktree":
        findings += _from_gitleaks(_gitleaks(["git", "--pre-commit", "--staged", top], top), top, ref=":")
        findings += _from_gitleaks(_gitleaks(["git", "--pre-commit", top], top), top)
        untracked = _git(["ls-files", "--others", "--exclude-standard", "-z"], top) or ""
        findings += _gitleaks_untracked(top, [r for r in untracked.split("\0") if r])
    elif mode == "unpushed":
        findings += _from_gitleaks(_gitleaks(["git", "--log-opts=--branches --not --remotes", top], top), top)
    # one report per line: prefer the built-in finding (it carries a masked preview)
    seen, unique = set(), []
    for f in sorted(findings, key=lambda f: f["rule"].startswith("gitleaks:")):
        key = (f["path"], f["line"])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


def _scan_git_builtin(cwd, mode):
    diff_opts = ["-U0", "--no-color", "--no-ext-diff"]
    findings = []
    if mode == "staged":
        findings += scan_diff(_git(["diff", "--cached", *diff_opts], cwd) or "")
    elif mode == "worktree":
        has_head = _git(["rev-parse", "--verify", "-q", "HEAD"], cwd) is not None
        if has_head:
            findings += scan_diff(_git(["diff", "HEAD", *diff_opts], cwd) or "")
        else:
            findings += scan_diff(_git(["diff", "--cached", *diff_opts], cwd) or "")
            findings += scan_diff(_git(["diff", *diff_opts], cwd) or "")
        top = (_git(["rev-parse", "--show-toplevel"], cwd) or cwd).strip()
        untracked = _git(["ls-files", "--others", "--exclude-standard", "-z"], cwd) or ""
        for rel in filter(None, untracked.split("\0")):
            full = os.path.join(cwd, rel)
            try:
                if os.path.getsize(full) > MAX_FILE_BYTES:
                    continue
                with open(full, "rb") as f:
                    data = f.read()
            except OSError:
                continue
            if b"\0" in data[:8000]:
                continue  # binary
            findings += scan_text(data.decode("utf-8", "replace"), os.path.relpath(full, top))
    elif mode == "unpushed":
        log = _git(["log", "--branches", "--not", "--remotes", "-p", "--format=", *diff_opts], cwd) or ""
        findings += scan_diff(log)
    return findings


def format_findings(findings, limit=8):
    lines = ["- %s:%s — %s — %s" % (f["path"] or "?", f["line"], f["rule"], f["preview"])
             for f in findings[:limit]]
    if len(findings) > limit:
        lines.append("- … et %d autre(s)" % (len(findings) - limit))
    return "\n".join(lines)


def main():
    mode = "staged"
    args = [a for a in sys.argv[1:] if a != "--json"]
    for flag in ("--staged", "--worktree", "--unpushed"):
        if flag in args:
            mode = flag[2:]
            args.remove(flag)
    repo = args[0] if args else os.getcwd()
    findings = scan_git(repo, mode)
    if "--json" in sys.argv:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    elif findings:
        print("Secrets possibles (%s) :\n%s" % (mode, format_findings(findings, limit=50)))
    else:
        print("Aucun secret détecté (%s)." % mode)
    # 3 = findings, so callers (git hooks) can tell them apart from a crash (Python exits 1)
    return 3 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
