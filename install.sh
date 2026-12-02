#!/bin/sh
# Installs no-ai-voice for Claude Code.
#   curl -fsSL https://raw.githubusercontent.com/pchewlo/no-ai-voice/main/install.sh | sh
# Add the writing check too:
#   curl -fsSL https://raw.githubusercontent.com/pchewlo/no-ai-voice/main/install.sh | sh -s -- --hook
set -e
SRC="${NO_AI_VOICE_SRC:-https://raw.githubusercontent.com/pchewlo/no-ai-voice/main}"
DIR="$HOME/.claude"

get() {
  case "$SRC" in
    http*) curl -fsSL "$SRC/$1" -o "$2" ;;
    *) cp "$SRC/$1" "$2" ;;
  esac
}

mkdir -p "$DIR/skills/no-ai-voice"
get RULES.md "$DIR/no-ai-voice.md"
get skills/no-ai-voice/SKILL.md "$DIR/skills/no-ai-voice/SKILL.md"
get skills/no-ai-voice/eval.md "$DIR/skills/no-ai-voice/eval.md"

# Load the rules in every session.
touch "$DIR/CLAUDE.md"
if ! grep -qF "@~/.claude/no-ai-voice.md" "$DIR/CLAUDE.md"; then
  printf '\n@~/.claude/no-ai-voice.md\n' >> "$DIR/CLAUDE.md"
fi

if [ "$1" = "--hook" ]; then
  mkdir -p "$DIR/hooks"
  get hooks/check.py "$DIR/hooks/no-ai-voice-check.py"
  python3 - "$DIR/settings.json" <<'PY'
import json, os, sys
path = sys.argv[1]
s = {}
if os.path.exists(path) and os.path.getsize(path):
    with open(path) as f:
        s = json.load(f)
hooks = s.setdefault("hooks", {})
def add(event, entry):
    entries = hooks.setdefault(event, [])
    cmd = entry["hooks"][0]["command"]
    if not any(h.get("command") == cmd for e in entries for h in e.get("hooks", [])):
        entries.append(entry)
add("PreToolUse", {"matcher": "Write|Edit|Artifact", "hooks": [
    {"type": "command", "command": "python3 ~/.claude/hooks/no-ai-voice-check.py pre", "timeout": 10}]})
add("Stop", {"hooks": [
    {"type": "command", "command": "python3 ~/.claude/hooks/no-ai-voice-check.py stop", "timeout": 10}]})
with open(path, "w") as f:
    json.dump(s, f, indent=2)
PY
  echo "Installed the rules, the /no-ai-voice skill and the writing check. Restart Claude Code."
else
  echo "Installed the rules and the /no-ai-voice skill. Restart Claude Code."
fi
