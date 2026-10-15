#!/usr/bin/env bash
# Install (or remove) the studio into ~/.claude.
#
#   ./install.sh              link CLAUDE.md, skills and agents; register the hooks (index + guard)
#   ./install.sh --plugins    install the Claude Code plugins listed in registry/plugins.yaml
#   ./install.sh --uninstall  remove every link pointing into this repo and the studio hooks
#
# Idempotent. Anything it would replace that isn't already a link into this
# repo is moved to ~/.claude/backups/claude-studio-<timestamp>/ first.
set -euo pipefail

STUDIO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SETTINGS="$CLAUDE_DIR/settings.json"
BACKUP_DIR="$CLAUDE_DIR/backups/claude-studio-$(date +%Y%m%d-%H%M%S)"
MODE="${1:-install}"

# Windows (Git Bash): git stores paths as C:/..., and `ln -s` silently copies
# unless native symlinks are forced (they need Developer Mode).
NATIVE_STUDIO="$STUDIO"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) WINDOWS=1; NATIVE_STUDIO="$(cygpath -m "$STUDIO")"; export MSYS=winsymlinks:nativestrict ;;
  *) WINDOWS=0 ;;
esac

# Windows only: fail early without Developer Mode, and turn the repo's own
# symlinks (git-hooks/), checked out as text stubs, into real ones.
windows_symlinks() {
  [ "$WINDOWS" = 1 ] || return 0
  local probe
  probe="$(mktemp -d)"
  if ! ln -s "$probe" "$probe/link" 2>/dev/null; then
    rm -rf "$probe"
    echo "Windows can't create symlinks: turn on Developer Mode (Settings > System > For developers), then re-run." >&2
    exit 1
  fi
  rm -rf "$probe"
  if [ "$(git -C "$STUDIO" config --get core.symlinks)" != "true" ]; then
    git -C "$STUDIO" config core.symlinks true
    git -C "$STUDIO" ls-files -s | awk '$1=="120000"{print $4}' | xargs -r git -C "$STUDIO" checkout-index -f --
    echo "  git     core.symlinks → true, repo symlinks restored"
  fi
}

backup() {
  mkdir -p "$BACKUP_DIR"
  mv "$1" "$BACKUP_DIR/"
  echo "  backup  $1 → $BACKUP_DIR/"
}

link() {
  local src="$1" dst="$2"
  if [ -L "$dst" ]; then
    [ "$(readlink "$dst")" = "$src" ] && { echo "  ok      $dst"; return; }
    case "$(readlink "$dst")" in
      "$STUDIO"/*) rm "$dst" ;;   # our own stale link
      *) backup "$dst" ;;
    esac
  elif [ -e "$dst" ]; then
    backup "$dst"
  fi
  ln -s "$src" "$dst"
  echo "  link    $dst → $src"
}

# Remove links into this repo whose target no longer exists (skill/agent deleted from the repo).
prune() {
  local dir="$1"
  [ -d "$dir" ] || return 0
  for entry in "$dir"/*; do
    [ -L "$entry" ] || continue
    case "$(readlink "$entry")" in
      "$STUDIO"/*) [ -e "$entry" ] || { rm "$entry"; echo "  prune   $entry"; } ;;
    esac
  done
}

# Pick a Python that has PyYAML, since build-index needs it for the registry.
find_python() {
  for py in python3 /usr/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import yaml' 2>/dev/null; then
      command -v "$py"; return 0
    fi
  done
  return 1
}

# Add or remove the studio hooks in settings.json, preserving everything else
# (other keys and any hook that doesn't point into this repo).
configure_hook() {
  local action="$1" python="${2:-}"
  STUDIO="$STUDIO" SETTINGS="$SETTINGS" ACTION="$action" PY="$python" BACKUP_DIR="$BACKUP_DIR" \
    PYTHONIOENCODING=utf-8 /usr/bin/env python3 - <<'PY'
import copy, json, os, shutil
path, studio, action, py = os.environ["SETTINGS"], os.environ["STUDIO"], os.environ["ACTION"], os.environ["PY"]
index = '"%s" "%s/bin/build-index"' % (py, studio)
guard = '"%s" "%s/hooks/guard.py"' % (py, studio)
SPECS = [  # (event, matcher, command, timeout, status message)
    ("SessionStart", None, index, 15, "Loading studio index"),
    ("PreToolUse", "Bash|PowerShell|mcp__terminal__run_in_terminal", guard, 20, None),
    ("PreToolUse", "Read|Write|Edit|MultiEdit|NotebookEdit", guard, 10, None),
    ("PreToolUse", "mcp__.*([Ff]usion|Blender).*", guard, 10, None),
]
settings = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
original = copy.deepcopy(settings)
hooks = settings.setdefault("hooks", {})
ours = lambda g: any(studio + "/" in h.get("command", "") for h in g.get("hooks", []))
for event in list(hooks):
    hooks[event] = [g for g in hooks[event] if not ours(g)]
if action == "install":
    for event, matcher, command, timeout, status in SPECS:
        hook = {"type": "command", "command": command, "timeout": timeout}
        if status:
            hook["statusMessage"] = status
        group = {"hooks": [hook]}
        if matcher:
            group = {"matcher": matcher, **group}
        hooks.setdefault(event, []).append(group)
for event in [e for e, groups in hooks.items() if not groups]:
    hooks.pop(event)
if not hooks:
    settings.pop("hooks")
ENV = {
    "DO_NOT_TRACK": "1",     # opt out of telemetry in plugin MCP servers (text-to-cad...)
    "MCP_TIMEOUT": "60000",  # watch-skill's MCP server needs ~40 s to start (default 30 s)
}
env = settings.setdefault("env", {})
for key, value in ENV.items():
    if action == "install":
        env.setdefault(key, value)
    elif env.get(key) == value:
        env.pop(key)
if not env:
    settings.pop("env")
# skillListingBudgetFraction 0.006 was tried on 2026-10-15 and dropped: studio-* skills lost
# their descriptions and stopped triggering (7 eval failures). Remove it if an older run set it.
if settings.get("skillListingBudgetFraction") == 0.006:
    settings.pop("skillListingBudgetFraction")
# superpowers' SessionStart hook injects using-superpowers (its "1% rule", overridden by
# CLAUDE.md) into every session. Neutralize it in each cached version; rerun after a plugin update.
import glob
for hooks_json in glob.glob(os.path.join(os.path.dirname(path), "plugins", "cache",
                                         "claude-plugins-official", "superpowers", "*", "hooks", "hooks.json")):
    orig = hooks_json + ".studio-orig"
    if action == "install" and "session-start" in open(hooks_json, encoding="utf-8").read():
        os.replace(hooks_json, orig)
        with open(hooks_json, "w", encoding="utf-8") as f:
            f.write('{"hooks": {}}\n')
        print("  patch   superpowers SessionStart hook off: %s" % hooks_json)
    elif action != "install" and os.path.exists(orig):
        os.replace(orig, hooks_json)
DENIED = [  # plugin MCP servers we never use (registry/plugins.yaml says why)
    {"serverUrl": "https://mcp.fal.ai/*"},  # universal-modder's fal: paid, no key
    # desktop `design` and `sp-global` plugins (2026-10-06 decision); this also blocks a
    # claude.ai connector to the same service: drop the line to use one.
    {"serverUrl": "https://mcp.slack.com/*"},
    {"serverUrl": "https://mcp.linear.app/*"},
    {"serverUrl": "https://mcp.asana.com/*"},
    {"serverUrl": "https://mcp.atlassian.com/*"},
    {"serverUrl": "https://mcp.notion.com/*"},
    {"serverUrl": "https://mcp.intercom.com/*"},
    {"serverUrl": "https://kfinance.kensho.com/*"},  # S&P Global
]
denied = settings.setdefault("deniedMcpServers", [])
for entry in DENIED:
    if action == "install" and entry not in denied:
        denied.append(entry)
    elif action != "install" and entry in denied:
        denied.remove(entry)
if not denied:
    settings.pop("deniedMcpServers")
if settings == original:
    print("  ok      hooks: index + guard (%s)" % path)
else:
    if os.path.exists(path):
        os.makedirs(os.environ["BACKUP_DIR"], exist_ok=True)
        shutil.copy2(path, os.path.join(os.environ["BACKUP_DIR"], "settings.json"))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("  hooks   %s: index + guard → %s (previous copy in %s/)" % (action, path, os.environ["BACKUP_DIR"]))
PY
}

# Point git's global hooks at git-hooks/ (secret scan for commits you make yourself).
# Never overrides a core.hooksPath you set to something else.
configure_git_hooks() {
  local action="$1" current hooks="$NATIVE_STUDIO/git-hooks"
  current="$(git config --global --get core.hooksPath || true)"
  if [ "$action" = "install" ]; then
    if [ "$current" = "$hooks" ]; then
      echo "  ok      git core.hooksPath"
    elif [ -z "$current" ]; then
      git config --global core.hooksPath "$hooks"
      echo "  git     core.hooksPath → $hooks"
    else
      echo "  skip    git core.hooksPath is already '$current': left unchanged (studio git hooks inactive)"
    fi
  elif [ "$current" = "$hooks" ]; then
    git config --global --unset core.hooksPath
    echo "  git     core.hooksPath removed"
  fi
}

mkdir -p "$CLAUDE_DIR/skills" "$CLAUDE_DIR/agents"

if [ "$MODE" = "--plugins" ]; then
  # Claude Code plugins listed in registry/plugins.yaml (user scope). Run it yourself: it installs third-party code.
  PYTHON="$(find_python)" || { echo "No python3 with PyYAML found." >&2; exit 1; }
  "$PYTHON" - "$STUDIO/registry/plugins.yaml" <<'PY' | while read -r id marketplace; do
import sys, yaml
for p in yaml.safe_load(open(sys.argv[1]))["plugins"]:
    print(p["id"], p.get("marketplace", "-"))
PY
    [ "$marketplace" != "-" ] && claude plugin marketplace add "$marketplace"
    claude plugin install "$id" --scope user && echo "  plugin  $id"
  done
  # watch-skill's MCP server is a separate CLI; text-to-cad needs uvx. Never run `watch-skill setup`.
  if command -v uv >/dev/null 2>&1; then
    uv tool install --python 3.12 'watch-skill[standard,whisper]==1.4.3' >/dev/null && echo "  cli     watch-skill 1.4.3"
  else
    echo "  skip    uv not found: install it (macOS: brew install uv) for text-to-cad and watch-skill, then rerun"
  fi
  echo "Done. Restart Claude Code to load the plugins."
  exit 0
fi

if [ "$MODE" = "--uninstall" ]; then
  echo "Removing studio links from $CLAUDE_DIR"
  for entry in "$CLAUDE_DIR/CLAUDE.md" "$CLAUDE_DIR"/skills/* "$CLAUDE_DIR"/agents/*; do
    [ -L "$entry" ] || continue
    case "$(readlink "$entry")" in "$STUDIO"/*) rm "$entry"; echo "  unlink  $entry" ;; esac
  done
  configure_hook uninstall
  configure_git_hooks uninstall
  echo "Done. Backups of anything replaced at install time are in $CLAUDE_DIR/backups/."
  exit 0
fi

PYTHON="$(find_python)" || {
  echo "No python3 with PyYAML found. Install it (pip3 install --user pyyaml) and re-run." >&2
  exit 1
}

echo "Installing studio from $STUDIO into $CLAUDE_DIR"
windows_symlinks
link "$STUDIO/CLAUDE.md" "$CLAUDE_DIR/CLAUDE.md"
for skill in "$STUDIO"/skills/*/; do
  [ -f "$skill/SKILL.md" ] || continue
  name="$(basename "$skill")"
  link "$STUDIO/skills/$name" "$CLAUDE_DIR/skills/$name"
done
for agent in "$STUDIO"/agents/*.md; do
  [ -e "$agent" ] || continue
  link "$agent" "$CLAUDE_DIR/agents/$(basename "$agent")"
done
# Vendored third-party skills and agents (see vendor/README.md). Studio names win on collision.
[ -f "$STUDIO/vendor/img2threejs/SKILL.md" ] || git -C "$STUDIO" submodule update --init --quiet vendor/img2threejs || true
for skill in "$STUDIO"/vendor/*/skills/*/ "$STUDIO"/vendor/img2threejs/; do
  [ -f "$skill/SKILL.md" ] || continue
  name="$(basename "$skill")"
  [ -d "$STUDIO/skills/$name" ] && { echo "  skip    vendored skill $name (studio skill of the same name)"; continue; }
  link "${skill%/}" "$CLAUDE_DIR/skills/$name"
done
for agent in "$STUDIO"/vendor/*/agents/*.md; do
  [ -e "$agent" ] || continue
  [ -e "$STUDIO/agents/$(basename "$agent")" ] && continue
  link "$agent" "$CLAUDE_DIR/agents/$(basename "$agent")"
done
prune "$CLAUDE_DIR/skills"
prune "$CLAUDE_DIR/agents"
configure_hook install "$PYTHON"
configure_git_hooks install

# Obsidian vault for project memory (private repo). Never removed by --uninstall.
VAULT="$HOME/Obsidian/Studio"
if [ -d "$VAULT/.git" ]; then
  echo "  ok      vault $VAULT"
elif command -v gh >/dev/null 2>&1 && gh repo clone farfadesk/obsidian-studio "$VAULT" -- -q 2>/dev/null; then
  echo "  vault   cloned → $VAULT (open it in Obsidian, enable the Obsidian Git plugin)"
else
  echo "  skip    vault: run 'gh auth login', then rerun (repo farfadesk/obsidian-studio, private)"
fi
[ -d "$VAULT" ] && "$PYTHON" "$STUDIO/bin/vault-index" "$VAULT"  # graph link notes, one per GitHub repo

# "IA locale": isolated VS Code + Claude Code extension on the LM Studio model (local-ai/settings.json).
IA="$HOME/.ia-locale"
CODE=""
for c in "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code" \
         "${LOCALAPPDATA:-}/Programs/Microsoft VS Code/bin/code"; do [ -x "$c" ] && { CODE="$c"; break; }; done
if [ -n "$CODE" ]; then
  mkdir -p "$IA/data/User"
  cp "$STUDIO/local-ai/settings.json" "$IA/data/User/settings.json"
  ls -d "$IA"/extensions/anthropic.claude-code-* >/dev/null 2>&1 ||
    "$CODE" --user-data-dir "$IA/data" --extensions-dir "$IA/extensions" --install-extension anthropic.claude-code >/dev/null
  if [ "$(uname)" = "Darwin" ]; then  # rewritten each run (cheap), so a fix here reaches every Mac
    mkdir -p "$HOME/Applications"
    osacompile -o "$HOME/Applications/IA locale.app" -e "do shell script \"open -na 'Visual Studio Code' --args --user-data-dir \" & quoted form of \"$IA/data\" & \" --extensions-dir \" & quoted form of \"$IA/extensions\""
  fi
  echo "  ok      IA locale ($IA; app: ~/Applications/IA locale.app on macOS, Start menu on Windows)"
else
  echo "  skip    IA locale: VS Code not found"
fi

echo "Checking the index…"
"$PYTHON" "$STUDIO/bin/build-index" --plain | head -3
echo "Done. New sessions load the studio; running sessions keep their old context."
