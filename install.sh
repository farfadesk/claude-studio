#!/usr/bin/env bash
# Install (or remove) the studio into ~/.claude.
#
#   ./install.sh              link CLAUDE.md, skills and agents; register the SessionStart hook
#   ./install.sh --uninstall  remove every link pointing into this repo and the studio hook
#
# Idempotent. Anything it would replace that isn't already a link into this
# repo is moved to ~/.claude/backups/claude-studio-<timestamp>/ first.
set -euo pipefail

STUDIO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SETTINGS="$CLAUDE_DIR/settings.json"
BACKUP_DIR="$CLAUDE_DIR/backups/claude-studio-$(date +%Y%m%d-%H%M%S)"
MODE="${1:-install}"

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

# Add or remove the studio SessionStart hook in settings.json, preserving everything else.
configure_hook() {
  local action="$1" python="${2:-}"
  STUDIO="$STUDIO" SETTINGS="$SETTINGS" ACTION="$action" PY="$python" BACKUP_DIR="$BACKUP_DIR" \
    /usr/bin/env python3 - <<'PY'
import copy, json, os, shutil
path, studio, action, py = os.environ["SETTINGS"], os.environ["STUDIO"], os.environ["ACTION"], os.environ["PY"]
marker = studio + "/bin/build-index"
settings = json.load(open(path)) if os.path.exists(path) else {}
original = copy.deepcopy(settings)
hooks = settings.setdefault("hooks", {})
groups = [g for g in hooks.get("SessionStart", [])
          if not any(marker in h.get("command", "") for h in g.get("hooks", []))]
if action == "install":
    groups.append({"hooks": [{
        "type": "command",
        "command": '"%s" "%s"' % (py, marker),
        "timeout": 15,
        "statusMessage": "Loading studio index",
    }]})
if groups:
    hooks["SessionStart"] = groups
else:
    hooks.pop("SessionStart", None)
if not hooks:
    settings.pop("hooks")
if settings == original:
    print("  ok      SessionStart hook (%s)" % path)
else:
    if os.path.exists(path):
        os.makedirs(os.environ["BACKUP_DIR"], exist_ok=True)
        shutil.copy2(path, os.path.join(os.environ["BACKUP_DIR"], "settings.json"))
    with open(path, "w") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("  hook    SessionStart %s → %s (previous copy in %s/)" % (action, path, os.environ["BACKUP_DIR"]))
PY
}

mkdir -p "$CLAUDE_DIR/skills" "$CLAUDE_DIR/agents"

if [ "$MODE" = "--uninstall" ]; then
  echo "Removing studio links from $CLAUDE_DIR"
  for entry in "$CLAUDE_DIR/CLAUDE.md" "$CLAUDE_DIR"/skills/* "$CLAUDE_DIR"/agents/*; do
    [ -L "$entry" ] || continue
    case "$(readlink "$entry")" in "$STUDIO"/*) rm "$entry"; echo "  unlink  $entry" ;; esac
  done
  configure_hook uninstall
  echo "Done. Backups of anything replaced at install time are in $CLAUDE_DIR/backups/."
  exit 0
fi

PYTHON="$(find_python)" || {
  echo "No python3 with PyYAML found. Install it (pip3 install --user pyyaml) and re-run." >&2
  exit 1
}

echo "Installing studio from $STUDIO into $CLAUDE_DIR"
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
prune "$CLAUDE_DIR/skills"
prune "$CLAUDE_DIR/agents"
configure_hook install "$PYTHON"

echo "Checking the index…"
"$PYTHON" "$STUDIO/bin/build-index" --plain | head -3
echo "Done. New sessions load the studio; running sessions keep their old context."
