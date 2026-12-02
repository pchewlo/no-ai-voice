# no-ai-voice

Rules that stop Claude and ChatGPT writing like AI.

## Claude Code

Paste this into Claude Code:

```
Install https://github.com/pchewlo/no-ai-voice
```

Or run it yourself:

```sh
curl -fsSL https://raw.githubusercontent.com/pchewlo/no-ai-voice/main/install.sh | sh
```

To also block replies and files that break the rules:

```sh
curl -fsSL https://raw.githubusercontent.com/pchewlo/no-ai-voice/main/install.sh | sh -s -- --hook
```

Restart Claude Code afterwards.

## Claude.ai or ChatGPT

Copy [SHORT.md](SHORT.md) into your settings:

- Claude.ai: Settings, Profile, personal preferences
- ChatGPT: Settings, Personalization, Custom instructions

For a Claude.ai project, paste [RULES.md](RULES.md) into the project instructions instead.

## How it works

[RULES.md](RULES.md) is a plain list of what to cut: patterns like contrast framing, setup lines and closing aphorisms, a list of words, and rules on overclaiming and page copy. The installer adds it to `~/.claude/CLAUDE.md`, which Claude Code reads at the start of every session.

The installer also adds a skill. Type `/no-ai-voice` on any draft and Claude edits it against the rules, or ask it to only flag problems. Claude also picks it up when you ask for writing to sound less like AI.

Instructions alone still slip, so the optional check is a [hook](hooks/check.py) that runs on every file Claude writes and every reply it sends. If it finds a banned pattern, it stops the write or asks Claude for a rewrite. To let a file through on purpose, put `copycheck:off` anywhere in it.

## Credit

The editing skill is built on Peter Yang's [no-ai-slop](https://github.com/petergyang/no-ai-slop) (MIT). The rest came from months of correcting Claude on my own projects.
