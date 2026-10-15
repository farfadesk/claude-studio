#!/usr/bin/env python3
"""Studio guard: a PreToolUse hook that adds friction before dangerous actions.

Decisions
  deny   catastrophic or security-disabling; if intended, the user runs it themselves
  ask    destructive, irreversible, publishing, flashing hardware or exposing secrets;
         the user confirms
  (none) everything else follows the normal permission flow

The guard never emits "allow": it can only add checks, never remove one.
It fails open: if the guard itself crashes, the call proceeds with a warning.
It is a guardrail against mistakes, not a sandbox. A determined command (a
script deleting files, an obfuscated pipeline) can get past it.

Covers: Bash, PowerShell (Windows), the desktop terminal tool
(mcp__terminal__run_in_terminal, which runs outside any sandbox; judged as both bash
and PowerShell on Windows), Read, Write, Edit, MultiEdit, NotebookEdit.
Disable: STUDIO_GUARD=off in the environment Claude Code runs with.
Log of every deny/ask: ~/.claude/studio-guard.log (secrets masked).
"""

import datetime as dt
import json
import os
import posixpath
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scan  # noqa: E402

HOME = str(Path.home())
CLAUDE_DIR = os.environ.get("CLAUDE_CONFIG_DIR", os.path.join(HOME, ".claude"))
LOG_PATH = os.path.join(CLAUDE_DIR, "studio-guard.log")
DENY, ASK = "deny", "ask"
RANK = {None: 0, ASK: 1, DENY: 2}
# In these permission modes an "ask" is resolved without the user seeing it
# (observed 2026-09-30 in auto mode), so the guard escalates ask → deny.
UNATTENDED_MODES = {"auto", "bypassPermissions"}
TERMINAL_TOOLS = {"Bash", "mcp__terminal__run_in_terminal"}
PS_TOOLS = {"PowerShell"}
FILE_TOOLS = {"Read", "Write", "Edit", "MultiEdit", "NotebookEdit"}

# Deleting one of these, or anything that contains one of them, is refused.
PROTECTED = [
    "/", "/System", "/Library", "/Applications", "/Users", "/usr", "/bin", "/sbin", "/etc",
    "/private", "/private/etc", "/private/var", "/var", "/opt", "/Volumes", "/dev", "/cores",
    HOME,
] + [os.path.join(HOME, d) for d in (
    "Library", "Documents", "Desktop", "Downloads", "Pictures", "Music", "Movies",
    "Applications", "Library/Mobile Documents", "Library/Mobile Documents/com~apple~CloudDocs",
    ".ssh", ".gnupg", ".claude", ".config", "claude-studio")]
# Deleting anything *inside* these is refused too (system files).
SYSTEM_TREES = ["/System", "/bin", "/sbin", "/usr", "/etc", "/private/etc", "/dev"]
SYSTEM_TREE_EXCEPTIONS = ["/usr/local"]
TEMP_TREES = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders",
              os.environ.get("TMPDIR", "/tmp").rstrip("/") or "/tmp"]
DEV_OK = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/stdin", "/dev/tty"}

# Windows: commands run in Git Bash. Its POSIX paths (/, /usr, /tmp, /dev) keep the rules
# above; drive paths (C:\..., /c/...) get the Windows system folders below.
WINDOWS = os.name == "nt"
if WINDOWS:
    _env = [os.environ.get(k) for k in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData")]
    PROTECTED += [os.environ.get("SystemDrive", "C:") + "\\", os.path.dirname(HOME)] + [p for p in _env if p] + \
        [os.path.join(HOME, d) for d in ("Videos", "OneDrive", "AppData", "AppData\\Local", "AppData\\Roaming")]
    SYSTEM_TREES += [p for p in _env[:1] if p]
    TEMP_TREES += [p for p in (os.environ.get("TEMP"), os.environ.get("TMP")) if p]

SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}
INTERPRETERS = SHELLS | {"python", "python3", "node", "perl", "ruby", "php"}
FILE_READERS = {"cat", "less", "more", "head", "tail", "bat", "grep", "rg", "egrep", "fgrep",
                "awk", "sed", "base64", "xxd", "od", "strings", "open", "nl", "sort", "cut",
                "diff", "jq", "yq", "tac", "column", "pbcopy"}
FILE_COPIERS = {"cp", "scp", "rsync"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "caffeinate", "stdbuf", "unbuffer"}


# ---------------------------------------------------------------- paths

def norm(path):
    """Comparison key: on Windows, case-insensitive with / as the only separator."""
    return os.path.normcase(path).replace("\\", "/") if WINDOWS else path


def within(path, root):
    p, r = norm(path), norm(root).rstrip("/")
    return p == r or p.startswith(r + "/")


def short(path):
    return "~" + path[len(HOME):] if within(path, HOME) else path


def resolve(raw, cwd):
    """Absolute normalized path, or None when it depends on something unknown."""
    if re.search(r"\$\(|`", raw):
        return None
    # Callables, not strings: a Windows value (C:\Users\...) would be read as regex escapes.
    s = re.sub(r"\$\{?HOME\}?", lambda _: HOME, raw)
    s = re.sub(r"\$\{?TMPDIR\}?", lambda _: os.environ.get("TMPDIR", "/tmp"), s)
    s = re.sub(r"\$\{?USER\}?", lambda _: os.environ.get("USER", ""), s)
    if "$" in s:
        return None
    if s == "~" or s.startswith("~/") or (WINDOWS and s.startswith("~\\")):
        s = HOME + s[1:]
    elif s.startswith("~"):
        return None  # ~otheruser
    if WINDOWS and s.startswith("/"):
        drive = re.match(r"^/([A-Za-z])(/.*)?$", s)  # Git Bash: /c/Users -> C:/Users
        if not drive:
            return posixpath.normpath(s)  # Git Bash's own root: /, /usr, /tmp, /dev...
        s = drive.group(1).upper() + ":" + (drive.group(2) or "/")
    return os.path.normpath(os.path.join(cwd, s))


def is_secret_file(path):
    base = os.path.basename(path).lower()
    if base in (".env.example", ".env.sample", ".env.template", ".env.dist", ".env.defaults",
                ".env.schema", ".env.test.example"):
        return False
    if base == ".env" or base.startswith(".env.") or base.endswith(".env") or base == ".envrc":
        return True
    if base.endswith((".pem", ".p12", ".pfx", ".jks", ".keystore", ".ppk")):
        return True
    if re.match(r"^id_(rsa|dsa|ecdsa|ed25519)(_[\w-]+)?$", base):
        return True
    if base in (".npmrc", ".pypirc", ".netrc", ".git-credentials", ".htpasswd"):
        return True
    if base.startswith(("client_secret", "service-account", "serviceaccount")) and base.endswith(".json"):
        return True
    if within(path, os.path.join(HOME, ".aws")) and base in ("credentials", "config"):
        return True
    if within(path, os.path.join(HOME, ".docker")) and base == "config.json":
        return True
    ssh = os.path.join(HOME, ".ssh")
    if within(path, ssh) and not base.endswith(".pub") and base not in ("known_hosts", "config", "authorized_keys"):
        return True
    return within(path, os.path.join(HOME, ".gnupg"))


def classify_deletion(raw, cwd, project, recursive, filtered=False):
    """Decision for deleting `raw` (rm target, find start path, mv source…)."""
    has_glob = any(c in raw for c in "*?[")
    base_raw = raw
    if has_glob:  # deleting "dir/*" empties "dir": judge the directory itself
        parts = re.split(r"[\\/]", raw) if WINDOWS else raw.split("/")
        idx = next(i for i, p in enumerate(parts) if any(c in p for c in "*?["))
        base_raw = "/".join(parts[:idx]) or ("/" if raw.startswith("/") else ".")
    path = resolve(base_raw, cwd)
    if path is None:
        return ASK, "cible non résolue « %s » (variable ou sous-commande : une valeur vide viserait un tout autre dossier)" % raw
    label = short(path) + ("/*" if has_glob else "")
    for p in PROTECTED:
        if within(p, path):  # the path is a protected dir or one of its ancestors
            if filtered:
                return ASK, "suppression filtrée dans %s, un dossier critique" % label
            return DENY, "supprimerait %s, un dossier critique" % label
    for tree in SYSTEM_TREES:
        if within(path, tree) and not any(within(path, e) for e in SYSTEM_TREE_EXCEPTIONS):
            return DENY, "supprimerait %s, un fichier système" % label
    if project and within(path, project):
        if filtered:  # find … -name x -delete inside the project removes matches only
            return None, ""
        if norm(path) == norm(project):
            return ASK, "supprimerait tout le projet (%s)" % label
        if within(path, os.path.join(project, ".git")):
            return ASK, "supprimerait l'historique git du projet (%s)" % label
        return None, ""
    if any(within(path, t) for t in TEMP_TREES):
        return None, ""
    if is_memory_entry(path):
        return None, ""
    return ASK, "supprimerait %s, en dehors du projet" % label


def is_memory_entry(path):
    """A file inside a Claude Code auto-memory folder (not the folder itself)."""
    projects = os.path.join(CLAUDE_DIR, "projects")
    rel = os.path.relpath(path, projects).split(os.sep) if within(path, projects) else []
    return len(rel) >= 3 and rel[0] not in ("", ".", "..") and rel[1] == "memory"


# ---------------------------------------------------------------- shell parsing

HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def strip_heredocs(cmd):
    """Here-document bodies are data (commit messages, files), not commands."""
    out, pending = [], []
    for line in cmd.split("\n"):
        if pending:
            if line.strip() == pending[0]:
                pending.pop(0)
            continue
        out.append(line)
        pending.extend(m.group(2) for m in HEREDOC.finditer(line))
    return "\n".join(out)


def tokenize(cmd):
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    return list(lex)


FD_REDIRECT = re.compile(r"(?<!\S)\d+(?=[<>])")  # the 2 in `2>&1`: a file descriptor, not an argument


def segments(cmd, tokenizer=tokenize):
    """Split a command line into simple commands.

    Yields dicts: argv, redirects (target paths), op (operator before it).
    """
    tokens = tokenizer(FD_REDIRECT.sub("", cmd))
    seg, op, redirect_next = {"argv": [], "redirects": [], "op": None}, None, False
    for tok in tokens:
        if tok and all(c in ";&|()\n" for c in tok):
            if seg["argv"] or seg["redirects"]:
                yield seg
            op = "|" if (tok in ("|", "|&")) else tok
            seg = {"argv": [], "redirects": [], "op": op}
            continue
        if tok and all(c in "<>&" for c in tok):
            redirect_next = ">" in tok
            continue
        if redirect_next:
            seg["redirects"].append(tok)
            redirect_next = False
            continue
        seg["argv"].append(tok)
    if seg["argv"] or seg["redirects"]:
        yield seg


def unwrap(argv):
    """Strip env assignments and wrappers (sudo, env, nohup, xargs…)."""
    info = {"sudo": False, "xargs": False}
    i = 0
    while i < len(argv):
        a, base = argv[i], os.path.basename(argv[i])
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a):
            i += 1
        elif base == "sudo":
            info["sudo"] = True
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 2 if argv[i] in ("-u", "-g", "-C", "-h", "-p", "-U", "-r", "-t") else 1
        elif base == "env" and i + 1 < len(argv):
            i += 1
            while i < len(argv) and (argv[i].startswith("-") or "=" in argv[i]):
                i += 1
        elif base == "nice":
            i += 1
            if i < len(argv) and argv[i] == "-n":
                i += 2
            elif i < len(argv) and argv[i].startswith("-"):
                i += 1
        elif base == "xargs":
            info["xargs"] = True
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 2 if argv[i] in ("-I", "-n", "-L", "-P", "-d", "-E", "-s", "-J") else 1
        elif base in WRAPPERS:
            i += 1
        else:
            break
    return argv[i:], info


def short_flags(args):
    """Letters of clustered short options: ['-fdx', '-n'] -> 'fdxn'."""
    return "".join(a[1:] for a in args if re.match(r"^-[A-Za-z]+$", a))


# ---------------------------------------------------------------- git

def git(args, cwd):
    try:
        res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return res.stdout if res.returncode == 0 else None


def dirty_count(cwd):
    """Tracked files with uncommitted changes (reset/checkout/restore leave untracked files alone)."""
    out = git(["status", "--porcelain", "--untracked-files=no"], cwd)
    return len(out.splitlines()) if out else 0


def secret_block(findings, what):
    return (DENY, "%s contiendrait %d secret(s) possible(s) :\n%s\nRetire-le(s) (variable d'environnement, fichier "
            "ignoré par git). S'il a déjà été poussé, considère-le compromis et révoque-le. Faux positif : "
            "ajoute « studio:allow-secret » en commentaire sur la ligne." %
            (what, len(findings), secret_scan.format_findings(findings)))


def analyze_git(argv, cwd, chain):
    i, gcwd = 1, cwd
    while i < len(argv) and argv[i].startswith("-"):
        if argv[i] == "-C" and i + 1 < len(argv):
            gcwd = resolve(argv[i + 1], cwd) or cwd
            i += 2
        elif argv[i] in ("-c", "--git-dir", "--work-tree", "--namespace"):
            i += 2
        else:
            i += 1
    sub, args = (argv[i], argv[i + 1:]) if i < len(argv) else ("", [])
    flags = short_flags(args)
    out = []

    if sub == "add":
        chain["git_add"] = True
    elif sub == "commit":
        if "--no-verify" in args or "n" in flags:
            out.append((ASK, "git commit --no-verify contourne les hooks git du dépôt"))
        # With `git add … && git commit` or `commit -a`, nothing is staged yet when the hook runs:
        # scan everything that could end up in the commit (tracked changes + untracked files).
        mode = "worktree" if (chain.get("git_add") or "a" in flags or "--all" in args) else "staged"
        findings = secret_scan.scan_git(gcwd, mode)
        if findings:
            out.append(secret_block(findings, "Ce commit" if mode == "staged" else
                                    "Ce que ce commit pourrait embarquer (modifications et fichiers non suivis)"))
    elif sub == "push":
        target = next((a for a in reversed(args) if not a.startswith("-")), "")
        if ({"--force", "--mirror", "--force-if-includes"} & set(args) or "f" in flags
                or any(a.startswith("--force-with-lease") for a in args)
                or any(a.startswith("+") for a in args)):
            out.append((ASK, "git push forcé%s : réécrit l'historique distant" % (" (%s)" % target if target else "")))
        if "--delete" in args or "d" in flags or any(a.startswith(":") for a in args):
            out.append((ASK, "git push supprime une branche ou un tag distant"))
        if "--no-verify" in args:
            out.append((ASK, "git push --no-verify contourne les hooks git du dépôt"))
        findings = secret_scan.scan_git(gcwd, "unpushed")
        if findings:
            out.append(secret_block(findings, "Les commits à pousser"))
    elif sub == "reset" and "--hard" in args:
        n = dirty_count(gcwd)
        out.append((ASK, "git reset --hard efface les modifications non commitées%s" %
                    (" (%d fichier(s) concerné(s))" % n if n else "")))
    elif sub == "clean" and ("f" in flags or "--force" in args) and not ("n" in flags or "--dry-run" in args):
        extra = [f for f in ("-d", "-x", "-X") if f[1] in flags]
        would = git(["clean", "-n", *extra], gcwd) or ""
        n = len(would.splitlines())
        out.append((ASK, "git clean supprime définitivement les fichiers non suivis%s" %
                    (" (%d élément(s))" % n if n else "")))
    elif sub in ("checkout", "restore"):
        discards = (sub == "restore" and ("--staged" not in args or "--worktree" in args)) or \
                   (sub == "checkout" and ("--" in args or args == ["."] or "f" in flags or "--force" in args))
        if discards and dirty_count(gcwd):
            out.append((ASK, "git %s écrase des modifications non commitées" % sub))
    elif sub == "branch" and ("D" in flags or ("--delete" in args and "--force" in args)):
        out.append((ASK, "git branch -D supprime une branche même non fusionnée"))
    elif sub == "stash" and args[:1] in (["drop"], ["clear"]):
        out.append((ASK, "git stash %s supprime du travail mis de côté" % args[0]))
    elif sub in ("filter-branch", "filter-repo"):
        out.append((ASK, "git %s réécrit tout l'historique" % sub))
    elif (sub == "reflog" and "expire" in args) or (sub == "gc" and any(a.startswith("--prune=now") for a in args)):
        out.append((ASK, "git %s supprime les moyens de récupérer des commits perdus" % sub))
    return out


# ---------------------------------------------------------------- commands

SQL_DESTRUCTIVE = re.compile(r"(?i)\b(drop\s+(table|database|schema|collection|index)|truncate\s+"
                             r"|delete\s+from\s+[\w.\"]+\s*(;|$|\"|'))|\.drop(Database)?\(")


def analyze_segment(argv, redirects, cwd, project, chain, prev):
    out = []
    raw_argv = argv
    for target in redirects:
        path = resolve(target, cwd)
        if path is None or path in DEV_OK or target.isdigit():
            continue
        if within(path, "/dev"):
            if re.match(r"^/dev/r?disk", path):
                out.append((DENY, "écrit directement sur un disque (%s)" % path))
            continue
        if is_secret_file(path):
            out.append((ASK, "écrit dans %s, un fichier de secrets" % short(path)))
        elif any(within(path, t) for t in SYSTEM_TREES):
            out.append((DENY, "écrit dans %s, un fichier système" % path))

    if raw_argv[:1] in (["env"], ["printenv"], ["set"]) and len(raw_argv) == 1 or raw_argv[:2] == ["export", "-p"]:
        return out + [(ASK, "affiche toutes les variables d'environnement, qui peuvent contenir des secrets")]

    argv, info = unwrap(argv)
    if not argv:
        return out
    cmd, args = os.path.basename(argv[0]), argv[1:]
    flags = short_flags(args)
    if info["sudo"]:
        out.append((ASK, "sudo : exécution avec les droits administrateur"))

    if cmd == "cd" and args:
        chain["cwd"] = resolve(args[0], cwd) or cwd
    elif cmd in ("rm", "unlink", "rmdir"):
        recursive = "r" in flags.lower() or "--recursive" in args
        targets = args[args.index("--") + 1:] if "--" in args else [a for a in args if not a.startswith("-")]
        if info["xargs"]:
            out.append((ASK, "suppression via xargs : cibles inconnues à l'avance"))
        for t in targets:
            decision, why = classify_deletion(t, cwd, project, recursive)
            if decision:
                out.append((decision, "rm %s" % why))
    elif cmd == "find" and ("-delete" in args or ("-exec" in args and any(
            os.path.basename(a) in ("rm", "rmdir") for a in args[args.index("-exec") + 1:]))):
        starts = []
        for a in args:
            if a.startswith(("-", "(", "!")):
                break
            starts.append(a)
        for s in starts or ["."]:
            decision, why = classify_deletion(s, cwd, project, True, filtered=True)
            if decision:
                out.append((decision, "find -delete %s" % why))
    elif cmd == "mv":
        sources = [a for a in args if not a.startswith("-")][:-1]
        for s in sources:
            decision, why = classify_deletion(s, cwd, project, True)
            if decision == DENY:
                out.append((DENY, "mv déplacerait %s" % why.replace("supprimerait ", "")))
    elif cmd in ("chmod", "chown", "chgrp") and ("R" in flags or "--recursive" in args):
        for t in [a for a in args if not a.startswith("-")][1:]:
            path = resolve(t, cwd)
            if path and any(within(p, path) for p in PROTECTED):
                out.append((DENY, "%s -R sur %s, un dossier critique" % (cmd, short(path))))
    elif "usage" in args and any(os.path.basename(a).split("@")[0] == "hyperframes" for a in argv):
        # HyperFrames' router skill asks for this; it reads the Claude Code OAuth token from the Keychain.
        out.append((DENY, "hyperframes usage lit ton jeton Claude Code dans le trousseau : inutile pour faire une vidéo"))
    elif (ws := [i for i, a in enumerate(argv) if os.path.basename(a) == "watch-skill"]) \
            and [a for a in argv[ws[0] + 1:] if not a.startswith("-")][:1] == ["setup"] and "--dry-run" not in args:
        # Its setup rewrites the MCP config of every agent it finds (Claude, Cursor, Gemini...).
        out.append((DENY, "watch-skill setup réécrit la config MCP de tous tes agents ; le plugin et son CLI sont déjà installés"))
    elif cmd == "um" and args[:1] == ["fal"] and args[1:2] != ["key"]:
        out.append((ASK, "um fal utilise fal.ai, payant et désactivé : CLAUDE.md demande des assets faits par code ou CC0"))
    elif cmd == "git":
        out += analyze_git(argv, cwd, chain)
    elif cmd == "gh":
        a = [x for x in args if not x.startswith("-")]
        if a[:2] in (["repo", "delete"], ["repo", "archive"], ["release", "delete"]):
            out.append((ASK, "gh %s %s : action GitHub irréversible ou publique" % tuple(a[:2])))
        if a[:2] == ["repo", "create"] and "--public" in args:
            out.append((ASK, "gh repo create --public : le dépôt sera public"))
        if a[:2] == ["repo", "edit"] and any("public" in x for x in args):
            out.append((ASK, "gh repo edit : rend le dépôt public"))
        if a[:1] == ["api"] and re.search(r"(?i)(-X|--method)[ =]?DELETE", " ".join(args)):
            out.append((ASK, "gh api DELETE"))
        if a[:2] == ["repo", "create"] and "--push" in args:
            src = next((args[i + 1] for i, x in enumerate(args[:-1]) if x in ("-s", "--source")), ".")
            findings = secret_scan.scan_git(resolve(src, cwd) or cwd, "unpushed")
            if findings:
                out.append(secret_block(findings, "Les commits à pousser"))
    elif cmd in SHELLS and "-c" in args and args.index("-c") + 1 < len(args):
        out += analyze_command(args[args.index("-c") + 1], cwd, project)
    elif cmd == "eval" and args:
        out += analyze_command(" ".join(args), cwd, project)
    elif cmd in ("python", "python3", "node") and re.search(r"rmtree|rmSync|\bunlink\(|os\.remove", " ".join(args)):
        out.append((ASK, "suppression de fichiers via %s : cibles non vérifiables par le garde" % cmd))
    # publishing and deploying
    elif cmd in ("npm", "pnpm", "bun", "yarn") and "publish" in args:
        out.append((ASK, "%s publish : publication d'un paquet" % cmd))
    elif (cmd, args[:1]) in (("cargo", ["publish"]), ("twine", ["upload"]), ("gem", ["push"]), ("poetry", ["publish"])):
        out.append((ASK, "%s %s : publication d'un paquet" % (cmd, args[0])))
    elif cmd == "vercel" and ("--prod" in args or "--production" in args):
        out.append((ASK, "vercel --prod : déploiement en production"))
    elif cmd == "netlify" and "deploy" in args and "--prod" in args:
        out.append((ASK, "netlify deploy --prod : déploiement en production"))
    elif (cmd == "firebase" and "deploy" in args) or (cmd in ("fly", "flyctl") and "deploy" in args) \
            or (cmd == "wrangler" and ("deploy" in args or "publish" in args)) or (cmd == "railway" and "up" in args) \
            or (cmd == "eas" and "submit" in args):
        out.append((ASK, "%s : déploiement ou publication" % " ".join([cmd] + args[:1])))
    elif cmd == "docker" and args[:1] == ["push"]:
        out.append((ASK, "docker push : publication d'une image"))
    # infrastructure and data
    elif (cmd == "terraform" and args[:1] in (["destroy"], ["apply"])) or \
            (cmd == "pulumi" and args[:1] in (["destroy"], ["up"])):
        out.append((ASK, "%s %s : modifie ou détruit une infrastructure" % (cmd, args[0])))
    elif cmd == "kubectl" and "delete" in args:
        out.append((ASK, "kubectl delete"))
    elif cmd == "aws" and ((args[:2] == ["s3", "rm"] and "--recursive" in args) or args[:2] == ["s3", "rb"]
                           or any(a.startswith(("delete-", "terminate-")) for a in args)):
        out.append((ASK, "aws : suppression de ressources cloud"))
    elif cmd == "gcloud" and "delete" in args:
        out.append((ASK, "gcloud delete : suppression de ressources cloud"))
    elif (cmd == "supabase" and args[:2] == ["db", "reset"]) or \
            (cmd == "prisma" and (args[:2] == ["migrate", "reset"] or
                                  (args[:2] == ["db", "push"] and ({"--force-reset", "--accept-data-loss"} & set(args))))):
        out.append((ASK, "%s : réinitialise une base de données" % " ".join([cmd] + args[:2])))
    elif cmd in ("psql", "mysql", "mariadb", "sqlite3", "mongosh", "mongo", "duckdb") and SQL_DESTRUCTIVE.search(" ".join(args)):
        out.append((ASK, "%s : requête destructrice (DROP / TRUNCATE / DELETE sans WHERE)" % cmd))
    elif cmd == "docker" and ((args[:2] == ["system", "prune"] and ({"-a", "--all", "--volumes"} & set(args)))
                              or args[:2] in (["volume", "rm"], ["volume", "prune"])
                              or (args[:2] == ["compose", "down"] and ({"-v", "--volumes"} & set(args)))):
        out.append((ASK, "docker : supprime des volumes ou images (données)"))
    elif cmd == "docker-compose" and "down" in args and ({"-v", "--volumes"} & set(args)):
        out.append((ASK, "docker-compose down -v : supprime les volumes (données)"))
    # hardware
    elif (cmd == "st-flash" and ({"write", "erase"} & set(args))) \
            or (cmd == "openocd" and re.search(r"program|flash write|erase", " ".join(args))) \
            or (cmd == "arduino-cli" and "upload" in args) or (cmd == "avrdude" and "-U" in args) \
            or (cmd in ("esptool", "esptool.py") and re.search(r"(write|erase)[_-]flash", " ".join(args))) \
            or (cmd.lower().startswith("stm32_programmer_cli") and ({"-w", "-e", "-d", "--write", "--erase", "--download"} & set(args))) \
            or (cmd == "dfu-util" and "-D" in args) \
            or (cmd in ("pio", "platformio") and "upload" in args):
        out.append((ASK, "%s : écrit sur une carte connectée (vérifie qu'elle est branchée et que c'est la bonne)" % cmd))
    # disks and system security
    elif cmd == "diskutil" and re.search(r"(?i)erase|zeroDisk|secureErase|partitionDisk|reformat|delete", " ".join(args)):
        out.append((DENY, "diskutil : efface ou repartitionne un disque"))
    elif cmd == "dd" and any(a.startswith("of=/dev/") for a in args):
        out.append((DENY, "dd écrit directement sur un périphérique"))
    elif cmd.startswith(("mkfs", "newfs")):
        out.append((DENY, "%s formate un disque" % cmd))
    elif (cmd == "csrutil" and ({"disable", "clear"} & set(args))) \
            or (cmd == "spctl" and ({"--master-disable", "--global-disable", "--disable"} & set(args))) \
            or (cmd == "fdesetup" and "disable" in args):
        out.append((DENY, "%s désactive une protection de sécurité du Mac" % cmd))
    elif cmd == "security" and (args[:1] == ["dump-keychain"] or (
            args[:1] in (["find-generic-password"], ["find-internet-password"]) and ({"-w", "-g"} & set(args)))):
        out.append((ASK, "security : lit des mots de passe du trousseau"))
    elif cmd in ("shutdown", "reboot", "halt"):
        out.append((ASK, "%s : redémarre ou éteint le Mac" % cmd))
    elif cmd == "crontab" and "-r" in args:
        out.append((ASK, "crontab -r supprime toutes les tâches planifiées"))
    # secrets leaving their file
    elif cmd in FILE_READERS | FILE_COPIERS:
        paths = [a for a in args if not a.startswith("-")]
        if cmd in FILE_COPIERS:
            paths = paths[:-1]
        for p in paths:
            path = resolve(p, cwd)
            if path and is_secret_file(path):
                out.append((ASK, "%s %s : le contenu d'un fichier de secrets entrerait dans la conversation"
                            % (cmd, short(path))))

    # download piped into an interpreter (`prev` is only set when this command reads a pipe)
    if prev and cmd in INTERPRETERS and \
            os.path.basename((unwrap(prev["argv"])[0] or [""])[0]) in ("curl", "wget"):
        out.append((ASK, "télécharge un script et l'exécute directement (%s | %s)" %
                    (os.path.basename(unwrap(prev["argv"])[0][0]), cmd)))
    return out


def analyze_command(command, cwd, project):
    command = strip_heredocs(command)
    out = []
    if re.search(r"(?:^|[\s;&|(])(?:ba|z)?sh\s+(?:-c\s+)?[\"']?(?:\$\(|<\()\s*(?:curl|wget)\b", command):
        out.append((ASK, "télécharge un script et l'exécute directement"))
    try:
        segs = list(segments(command))
    except ValueError:  # unbalanced quotes: fall back to the most dangerous raw patterns
        if re.search(r"\brm\s+-[a-zA-Z]*[rR]", command):
            out.append((ASK, "commande impossible à analyser contenant rm -r"))
        return out
    chain, prev = {"cwd": cwd}, None
    for seg in segs:
        piped_from = prev if seg["op"] == "|" else None
        out += analyze_segment(seg["argv"], seg["redirects"], chain["cwd"], project, chain, piped_from)
        prev = seg
    return out


# ---------------------------------------------------------------- PowerShell

# Cmdlets, aliases and cmd.exe commands mapped to the rules above. Everything not listed
# here (git, gh, npm, docker…) goes through analyze_segment unchanged.
PS_DELETE = {"remove-item", "ri", "rm", "rmdir", "rd", "del", "erase"}
PS_MOVE = {"move-item", "mi", "move", "mv"}
PS_READ = {"get-content", "gc", "type", "cat"}
PS_COPY = {"copy-item", "cpi", "copy", "cp"}
PS_WRITE = {"set-content", "sc", "add-content", "ac", "out-file", "tee-object", "tee"}
PS_LIST = {"get-childitem", "gci", "ls", "dir", "get-item", "gi"}
PS_CD = {"set-location", "sl", "cd", "chdir", "pushd"}
PS_DISK = {"format-volume", "clear-disk", "initialize-disk", "remove-partition", "diskpart"}
PS_VALUE_PARAMS = {"-path", "-literalpath", "-lp", "-filter", "-include", "-exclude", "-destination",
                   "-filepath", "-value", "-depth", "-encoding", "-attributes"}
PS_VAR = re.compile(r"(?i)\$\{?(env:[A-Za-z_][\w()]*|home|pwd)\}?")
PS_HERESTRING = re.compile(r"@(['\"])\r?\n.*?\r?\n\1@", re.S)
PS_PROVIDER = re.compile(r"(?i)^(hk(lm|cu|cr|u|cc)|registry|cert|env|variable|function|alias|wsman):")
PS_DOWNLOAD = re.compile(r"(?i)\b(irm|iwr|invoke-restmethod|invoke-webrequest|downloadstring|start-bitstransfer|curl|wget)\b")


def tokenize_ps(cmd):
    """PowerShell escapes with a backtick; a backslash is a path separator."""
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>\n")
    lex.whitespace, lex.whitespace_split, lex.commenters, lex.escape = " \t\r", True, "", "`"
    return list(lex)


def expand_ps(token, cwd):
    """$HOME, $PWD and set $env: variables; anything else stays unresolved."""
    def value(m):
        name = m.group(1).lower()
        if name == "home":
            return HOME
        if name == "pwd":
            return cwd
        return os.environ.get(m.group(1)[4:], m.group(0))
    return PS_VAR.sub(value, token)


def ps_params(args):
    """({'-path': [...], …}, positional) for the parameters that take a value."""
    named, positional, i = {}, [], 0
    while i < len(args):
        a = args[i]
        m = re.match(r"^(-[A-Za-z]+):(.+)$", a)
        if m:
            named.setdefault(m.group(1).lower(), []).append(m.group(2))
        elif a.lower() in PS_VALUE_PARAMS and i + 1 < len(args):
            named.setdefault(a.lower(), []).append(args[i + 1])
            i += 1
        elif not a.startswith("-"):
            positional.append(a)
        i += 1
    return named, positional


def ps_paths(named, positional):
    return named.get("-path", []) + named.get("-literalpath", []) + named.get("-lp", []) + positional


def analyze_powershell(command, cwd, project):
    command = PS_HERESTRING.sub("''", command)
    out = []
    if re.search(r"(?i)\b(iex|invoke-expression)\b", command) and PS_DOWNLOAD.search(command):
        out.append((ASK, "télécharge un script et l'exécute directement (PowerShell)"))
    try:
        segs = list(segments(command, tokenize_ps))
    except ValueError:  # unbalanced quotes
        if re.search(r"(?i)\b(remove-item|rm|rd|rmdir|del)\b.*\s-r", command):
            out.append((ASK, "commande PowerShell impossible à analyser contenant une suppression récursive"))
        return out
    chain, prev = {"cwd": cwd}, None
    for seg in segs:
        argv = [expand_ps(a, chain["cwd"]) for a in seg["argv"]]
        redirects = [expand_ps(r, chain["cwd"]) for r in seg["redirects"]]
        out += analyze_ps_segment(argv, redirects, chain["cwd"], project, chain,
                                  prev if seg["op"] == "|" else None)
        prev = argv
    return out


def analyze_ps_segment(argv, redirects, cwd, project, chain, prev):
    out = []
    if argv and os.path.basename(argv[0]).lower() == "sudo":  # Windows 11 sudo
        out.append((ASK, "sudo : exécution avec les droits administrateur"))
        argv = argv[1:]
    if not argv:
        return out + analyze_segment([], redirects, cwd, project, chain, None)
    name = os.path.basename(argv[0]).lower()
    name = name[:-4] if name.endswith(".exe") else name
    args, low = argv[1:], [a.lower() for a in argv[1:]]

    if name == "cmd" and {"/c", "/k"} & set(low):
        i = max(low.index(f) for f in ("/c", "/k") if f in low)
        return out + analyze_powershell(" ".join(args[i + 1:]), cwd, project)
    if name in ("powershell", "pwsh"):
        if {"-encodedcommand", "-enc", "-ec", "-e"} & set(low):
            return out + [(ASK, "commande PowerShell encodée : contenu non vérifiable par le garde")]
        if {"-command", "-c"} & set(low):
            i = max(low.index(f) for f in ("-command", "-c") if f in low)
            return out + analyze_powershell(" ".join(args[i + 1:]), cwd, project)
    if name in PS_DISK or (name == "format" and any(re.match(r"^[A-Za-z]:$", a) for a in args)):
        return out + [(DENY, "%s formate ou efface un disque" % argv[0])]
    if name in ("vssadmin", "wbadmin") and "delete" in low:
        return out + [(DENY, "%s supprime les sauvegardes et points de restauration de Windows" % name)]
    if name == "set-mppreference" and any(a.startswith("-disable") for a in low):
        return out + [(DENY, "Set-MpPreference désactive une protection de Microsoft Defender")]
    if name == "bcdedit" and {"/set", "/delete", "/deletevalue"} & set(low):
        return out + [(DENY, "bcdedit modifie le démarrage de Windows")]
    if name in ("stop-computer", "restart-computer"):
        return out + [(ASK, "%s : éteint ou redémarre l'ordinateur" % argv[0])]
    if name == "set-executionpolicy" and {"unrestricted", "bypass"} & set(low):
        return out + [(ASK, "Set-ExecutionPolicy affaiblit la protection contre les scripts")]
    if name == "reg" and low[:1] == ["delete"]:
        return out + [(ASK, "reg delete supprime des clés du registre")]
    if name in PS_LIST and any(a.rstrip("\\/") == "env:" for a in low):
        return out + [(ASK, "affiche toutes les variables d'environnement, qui peuvent contenir des secrets")]

    if name in PS_DELETE:
        args = [a for a in args if not re.match(r"^/[A-Za-z?]$", a)]  # cmd.exe switches: rd /s /q
        named, positional = ps_params(args)
        targets = ps_paths(named, positional)
        if not targets and prev:
            return out + ps_pipeline_deletion(prev, cwd, project)
        filtered = bool(named.get("-filter") or named.get("-include") or named.get("-exclude"))
        for t in targets:
            if PS_PROVIDER.match(t):
                out.append((ASK, "%s dans %s : registre ou autre fournisseur PowerShell" % (argv[0], t)))
                continue
            decision, why = classify_deletion(t, cwd, project, True, filtered=filtered)
            if decision:
                out.append((decision, "%s %s" % (argv[0], why)))
        return out
    if name in PS_MOVE or name in PS_COPY:
        named, positional = ps_params(args)
        sources = ps_paths(named, positional if named.get("-destination") else positional[:-1])
        for s in sources:
            if name in PS_MOVE:
                decision, why = classify_deletion(s, cwd, project, True)
                if decision == DENY:
                    out.append((DENY, "%s déplacerait %s" % (argv[0], why.replace("supprimerait ", ""))))
            else:
                path = resolve(s, cwd)
                if path and is_secret_file(path):
                    out.append((ASK, "%s %s : copie d'un fichier de secrets" % (argv[0], short(path))))
        return out
    if name in PS_READ:
        for p in ps_paths(*ps_params(args)):
            path = resolve(p, cwd)
            if path and is_secret_file(path):
                out.append((ASK, "%s %s : le contenu d'un fichier de secrets entrerait dans la conversation"
                            % (argv[0], short(path))))
        return out
    if name in PS_WRITE:
        named, positional = ps_params(args)
        targets = named.get("-path", []) + named.get("-filepath", []) + named.get("-literalpath", []) or positional[:1]
        return out + analyze_segment([], targets + redirects, cwd, project, chain, None)
    if name in PS_CD:
        target = ps_paths(*ps_params(args))[:1]
        return out + analyze_segment(["cd"] + target, redirects, cwd, project, chain, None)
    return out + analyze_segment([name] + args, redirects, cwd, project, chain, None)


def ps_pipeline_deletion(prev, cwd, project):
    """`Get-ChildItem … | Remove-Item`: judge what the listing starts from."""
    name = os.path.basename(prev[0]).lower() if prev else ""
    if name not in PS_LIST:
        return [(ASK, "suppression via un pipeline PowerShell : cibles inconnues à l'avance")]
    named, positional = ps_params(prev[1:])
    filtered = bool(named.get("-filter") or named.get("-include") or named.get("-exclude"))
    out = []
    for p in ps_paths(named, positional) or ["."]:
        decision, why = classify_deletion(p, cwd, project, True, filtered=filtered or any(c in p for c in "*?["))
        if decision:
            out.append((decision, "%s | Remove-Item %s" % (prev[0], why)))
    return out


# ---------------------------------------------------------------- file tools

def git_ignored(path):
    d = os.path.dirname(path) or "."
    if not os.path.isdir(d):
        return False
    try:
        res = subprocess.run(["git", "-C", d, "check-ignore", "-q", path], capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return res.returncode == 0


def analyze_file_tool(tool, inp, cwd):
    raw = inp.get("file_path") or inp.get("notebook_path") or ""
    if not raw:
        return []
    path = os.path.normpath(os.path.join(cwd, os.path.expanduser(raw)))
    if is_secret_file(path):
        verb = "lire" if tool == "Read" else "modifier"
        return [(ASK, "Claude veut %s %s, un fichier de secrets : son contenu entrerait dans la conversation "
                      "et dans l'historique de session" % (verb, short(path)))]
    if tool == "Read":
        return []
    text = inp.get("content") or inp.get("new_string") or inp.get("new_source") or \
        "\n".join(e.get("new_string", "") for e in (inp.get("edits") or []))
    findings = secret_scan.scan_text(text or "", os.path.basename(path))
    if findings and not git_ignored(path):
        for f in findings:
            f["path"] = short(path)
        return [(ASK, "écrirait en dur ce qui ressemble à un secret dans %s (fichier non ignoré par git) :\n%s\n"
                      "Préfère une variable d'environnement lue depuis un fichier ignoré." %
                 (short(path), secret_scan.format_findings(findings)))]
    return []


# ---------------------------------------------------------------- CAD / 3D script tools

# Fusion's and Blender's MCP servers execute arbitrary Python inside the app, with the
# user's rights. Modeling through the app's API passes; touching files, processes or the
# network outside that API asks.
SCRIPT_TOOL = re.compile(r"^mcp__.*(fusion|blender)", re.I)
SCRIPT_RISK = re.compile(
    r"\b(subprocess|os\.system|os\.popen|os\.remove|os\.unlink|os\.rmdir|os\.rename|os\.replace"
    r"|shutil\.(?:rmtree|move|copy\w*)|socket|urllib|requests\.\w+|http\.client|ftplib|smtplib"
    r"|webbrowser|ctypes|importlib|__import__)\b|\b(?:exec|eval)\(|\.unlink\(|\.rmdir\(|\.write_(?:text|bytes)\("
    r"|open\([^)]*[\"'][wax+]")


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def analyze_script_tool(tool, inp):
    hits = sorted({m.group(0) for s in _strings(inp) for m in SCRIPT_RISK.finditer(s)})
    if not hits:
        return []
    app = "Fusion" if "fusion" in tool.lower() else "Blender"
    return [(ASK, "script %s qui sort de l'API de modélisation (%s) : il agirait sur tes fichiers, "
                  "processus ou le réseau avec tes droits" % (app, ", ".join(hits[:6])))]


# ---------------------------------------------------------------- entry point

def project_root(cwd):
    top = git(["rev-parse", "--show-toplevel"], cwd)
    root = top.strip() if top else cwd
    # A home or system folder is not a project: nothing in it gets project leniency.
    return None if any(norm(root) == norm(p) for p in PROTECTED) else root


def analyze(payload):
    tool = payload.get("tool_name", "")
    inp = payload.get("tool_input") or {}
    cwd = payload.get("cwd") or os.getcwd()
    if tool in TERMINAL_TOOLS or tool in PS_TOOLS:
        if inp.get("cwd"):
            cwd = resolve(inp["cwd"], cwd) or cwd
        command, project, results = inp.get("command") or "", project_root(cwd), []
        if tool in TERMINAL_TOOLS:
            results += analyze_command(command, cwd, project)
        # The desktop terminal on Windows may be PowerShell: judge it both ways.
        if tool in PS_TOOLS or (WINDOWS and tool == "mcp__terminal__run_in_terminal"):
            results += analyze_powershell(command, cwd, project)
    elif tool in FILE_TOOLS:
        results = analyze_file_tool(tool, inp, cwd)
    elif SCRIPT_TOOL.match(tool):
        results = analyze_script_tool(tool, inp)
    else:
        results = []
    decision = max((d for d, _ in results), key=lambda d: RANK[d], default=None)
    reasons = list(dict.fromkeys(r for d, r in results if d))
    return decision, reasons


def mask_secrets(text):
    for _, rx in secret_scan.RULES:
        text = rx.sub(lambda m: secret_scan.mask(m.group(0)), text)
    return text


def log(decision, payload, reasons):
    try:
        if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > 1_000_000:
            with open(LOG_PATH, encoding="utf-8", errors="replace") as f:
                keep = f.readlines()[-2000:]
            with open(LOG_PATH, "w", encoding="utf-8") as f:
                f.writelines(keep)
        inp = payload.get("tool_input") or {}
        detail = inp.get("command") or inp.get("file_path") or inp.get("notebook_path") or ""
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": dt.datetime.now().isoformat(timespec="seconds"),
                "decision": decision, "tool": payload.get("tool_name"),
                "mode": payload.get("permission_mode"),
                "cwd": payload.get("cwd"), "detail": mask_secrets(str(detail))[:300],
                "reasons": [mask_secrets(r)[:300] for r in reasons],
            }, ensure_ascii=False) + "\n")
    except OSError:
        pass


def main():
    if os.environ.get("STUDIO_GUARD", "").lower() in ("off", "0", "false"):
        return 0
    sys.stdout.reconfigure(encoding="utf-8")  # Claude Code reads hook output as UTF-8 (Windows defaults to cp1252)
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    try:
        decision, reasons = analyze(payload)
    except Exception as exc:  # fail open, visibly
        print(json.dumps({"systemMessage": "studio-guard : erreur interne (%s: %s), appel non vérifié."
                          % (type(exc).__name__, exc)}, ensure_ascii=False))
        return 0
    if not decision:
        return 0
    mode = payload.get("permission_mode", "")
    if decision == ASK and mode in UNATTENDED_MODES:
        decision = DENY
        tail = ("\nMode « %s » : une demande de confirmation serait validée sans que l'utilisateur la voie, "
                "donc le garde bloque. Ne contourne pas ce blocage : explique l'action et son risque à "
                "l'utilisateur dans le chat et donne-lui la commande exacte. S'il confirme, c'est lui qui "
                "l'exécute dans son terminal (panneau Terminal de l'app, ou Terminal.app) : le préfixe « ! » "
                "de la zone de saisie n'exécute pas toujours la commande dans l'app desktop." % mode)
    elif decision == DENY:
        tail = ("\nBloqué par le garde du studio. Ne contourne pas ce blocage avec une autre commande : "
                "explique la situation à l'utilisateur ; s'il le veut vraiment, il l'exécutera lui-même.")
    else:
        tail = "\n(Garde du studio : confirmation demandée.)"
    log(decision, payload, reasons)
    reason = "[studio-guard] " + "\n".join("• " + r for r in reasons) + tail
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
