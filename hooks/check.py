#!/usr/bin/env python3
"""no-ai-voice check: blocks AI-sounding writing tics in Claude Code.

Modes:
  pre   PreToolUse: checks text being written (files, artifacts, Notion, Docs, Gmail) and denies the call.
  stop  Stop: checks Claude's last chat reply and asks for one rewrite.

Skip a single piece of text by including the marker  copycheck:off
"""
import json, os, re, sys

HOME = os.path.expanduser("~")
COPY_EXT = (".html", ".htm", ".md", ".mdx", ".txt")

PATTERNS = [
    # "Fuel, not reactor design, sets the pace"
    (r",\s+not\s+[^,.;:\n]{1,40},", "'X, not Y' contrast"),
    # "isn't X, it's Y" / "It's not X. It's Y"
    (r"\b(?:isn't|is not|aren't|wasn't|it's not|its not)\b[^.\n]{0,60}[,;:.—–-]\s*(?:it's|it is|they're|this is|that's)\b", "'not X, it's Y' contrast"),
    (r"\bnot\s+(?:just|only|merely)\b[^.\n]{0,60}\bbut\b", "'not just X but Y'"),
    # "slip on fuel before they slip on licensing"
    (r"\b(\w+) on [\w-]+ before (?:they|it|we|you) \1 on\b", "aphoristic closing line"),
    (r"\b(?:breaks|confirms|proves) (?:it|us wrong) (?:by|if)\b", "clipped invented label"),
    (r"\bbinding constraint\b", "consultant jargon"),
    (r"\btime-to-\w+ advantage\b", "consultant jargon"),
    (r"\bfinanceable\b", "consultant jargon"),
    (r"\b(?:delve|delves|delving|tapestry|paradigm shift|game[- ]changer|cutting-edge|best-in-class|world-class|seamless(?:ly)?|frictionless|supercharge|empower(?:s|ing)?|north star|move the needle|low-hanging fruit|synergy)\b", "banned word"),
    (r"\b(?:here's the thing|it's worth noting|at its core|the reality is|let's dive in|in today's world|what nobody tells you|the best part:|make no mistake|plot twist)\b", "throat-clearing / setup phrase"),
    (r"\bthe real (?:question|story|problem|issue|answer) is\b", "faux-insight setup"),
    (r"\b(?:thrilled|delighted|excited) to\b", "hype"),
    (r"\bthat's (?:it|the whole thing)\.", "dramatic fragment"),
]
EMDASH_LIMIT = 3

def strip_html(s):
    if "copycheck:off" in s:
        return "copycheck:off"
    s = re.sub(r"(?is)<style.*?</style>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    return s

def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)

def scan(text):
    if "copycheck:off" in text:
        return []
    hits = []
    for pat, label in PATTERNS:
        for m in re.finditer(pat, text, flags=re.I):
            a, b = max(0, m.start() - 50), min(len(text), m.end() + 50)
            snippet = " ".join(text[a:b].split())
            hits.append(f"- {label}: \"...{snippet}...\"")
            if len(hits) >= 12:
                return hits
    if text.count("—") > EMDASH_LIMIT:
        hits.append(f"- {text.count(chr(0x2014))} em dashes (limit {EMDASH_LIMIT}); use full stops or commas")
    return hits

def text_for_tool(name, inp):
    path = inp.get("file_path") or ""
    if name in ("Write", "Edit"):
        if not path.lower().endswith(COPY_EXT) or path.startswith(os.path.join(HOME, ".claude")):
            return ""
        t = inp.get("content") if name == "Write" else inp.get("new_string")
        return strip_html(t or "")
    if name == "Artifact":
        if inp.get("action", "publish") != "publish" or not path.lower().endswith(COPY_EXT):
            return ""
        try:
            with open(path, encoding="utf-8") as f:
                return strip_html(f.read())
        except OSError:
            return ""
    if name.startswith("mcp__"):
        return strip_html("\n".join(strings(inp)))
    return ""

def last_assistant_text(transcript):
    try:
        with open(transcript, encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "user" and not e.get("toolUseResult") and not e.get("isMeta"):
            msg = e.get("message", {})
            c = msg.get("content")
            if isinstance(c, str) or (isinstance(c, list) and any(x.get("type") == "text" for x in c if isinstance(x, dict))):
                return ""  # reached the user's turn without finding a reply
        if e.get("type") == "assistant":
            parts = [x.get("text", "") for x in e.get("message", {}).get("content", []) if isinstance(x, dict) and x.get("type") == "text"]
            if any(p.strip() for p in parts):
                return "\n".join(parts)
    return ""

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
    data = json.load(sys.stdin)
    if mode == "stop":
        if data.get("stop_hook_active"):
            return
        hits = scan(last_assistant_text(data.get("transcript_path", "")))
        if hits:
            print(json.dumps({"decision": "block", "reason":
                "Your last reply uses AI-sounding writing tics:\n" + "\n".join(hits) +
                "\nSend a corrected reply in plain spoken English. Don't apologise or mention this check."}))
        return
    hits = scan(text_for_tool(data.get("tool_name", ""), data.get("tool_input", {})))
    if hits:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "Copy check failed. Rewrite these lines the way a person would say them out loud, then retry:\n" + "\n".join(hits)}}))

if __name__ == "__main__":
    main()
