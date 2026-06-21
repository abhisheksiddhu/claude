#!/usr/bin/env python3
"""PreToolUse hook: deny publishing text that carries Claude attribution."""
import json
import os
import re
import subprocess
import sys

ARG = r"""(?:"[^"]*"|'[^']*'|[^\s;&|]+)"""
GIT = r"\bgit(?:\s+-[cC]\s+" + ARG + r"|\s+--?[\w-]+(?:=" + ARG + r")?)*\s+"
WRITES = re.compile(
    GIT + r"(?:commit|commit-tree|tag|merge|notes|revert|cherry-pick)\b"
    r"|\bgh\s+(?:pr|issue|release|api)\b"
    r"|\bcurl\b[^\n]*api\.github\.com"
)
PUSH = re.compile(GIT + r"push\b")
MESSAGE_FILE = re.compile(
    r"(?:--body-file|--notes-file|--file|--input|-F)(?:\s+|=)(?:\w+=)?@?(" + ARG + r")"
    r"|\s-[fd]\s+(?:\w+=)?@(" + ARG + r")"
)
HEREDOC = re.compile(r"^([^\n]*<<-?\s*([\"']?)(\w+)\2[^\n]*)\n.*?^\s*\3\s*$", re.M | re.S)
START = r"(?:^|(?<=[\"'`=]))[^\w\n]*"
MARKERS = [
    ("a Claude co-author trailer", START + r"co-authored-by:[^\n]*(?:\bclaude\b|@anthropic\.com)"),
    ("a Claude session trailer", START + r"claude-session(?:-id)?:"),
    ("a \"Generated with Claude\" line", START + r"generated (?:with|by) \[?claude\b"),
    ("a claude.ai session link", r"\bclaude\.ai/(?:code|chat|share|session|routine)"),
    ("a hidden Claude comment", r"<!--(?:(?!-->).)*\bclaude\b"),
]
MARKERS = [(n, re.compile(p, re.I | re.M | re.S if "<!--" in p else re.I | re.M)) for n, p in MARKERS]
TEXT_FIELDS = {"title", "body", "message", "commit_message", "commit_title", "comment", "description"}


def unquote(value):
    return value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'" else value


def find(text):
    text = text.replace("\\n", "\n")
    return [name for name, pattern in MARKERS if pattern.search(text)]


def workdir(command, cwd, end):
    before = command[:end]
    for match in re.finditer(r"(?:^|[;&|(\n])\s*cd\s+(" + ARG + r")", before):
        cwd = os.path.join(cwd, os.path.expanduser(unquote(match.group(1))))
    return cwd


def read(path, base):
    path = os.path.join(base, os.path.expanduser(unquote(path)))
    if not os.path.isfile(path) or os.path.getsize(path) > 1_000_000:
        return ""
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def unpushed(command, match, cwd):
    base = workdir(command, cwd, match.start())
    for flag in re.finditer(r"\s-C\s+(" + ARG + r")", match.group(0)):
        base = os.path.join(base, os.path.expanduser(unquote(flag.group(1))))
    result = subprocess.run(
        ["git", "-C", base, "log", "-200", "--format=%B", "HEAD", "--not", "--remotes"],
        capture_output=True, text=True, timeout=5,
    )
    return result.stdout if result.returncode == 0 else ""


def check_command(command, cwd):
    hits = []
    write = WRITES.search(HEREDOC.sub(r"\1", command))
    if write:
        hits += find(re.sub(r"\b(?:grep|rg)\b[^|;&\n]*", "", command))
        base = workdir(command, cwd, WRITES.search(command).start())
        for match in MESSAGE_FILE.finditer(command):
            hits += find(read(match.group(1) or match.group(2), base))
    push = PUSH.search(command) if PUSH.search(HEREDOC.sub(r"\1", command)) else None
    if push and find(unpushed(command, push, cwd)):
        hits.append("attribution in a commit that is not pushed yet (reword it first)")
    return hits


def check_fields(value, key=""):
    if isinstance(value, dict):
        return [hit for k, v in value.items() for hit in check_fields(v, k)]
    if isinstance(value, list):
        return [hit for item in value for hit in check_fields(item, key)]
    return find(value) if isinstance(value, str) and key.lower() in TEXT_FIELDS else []


def main():
    event = json.load(sys.stdin)
    args = event.get("tool_input") or {}
    if event.get("tool_name") == "Bash":
        hits = check_command(args.get("command") or "", event.get("cwd") or os.getcwd())
    else:
        hits = check_fields(args)
    if not hits:
        return
    reason = (
        "Blocked: this would publish " + "; ".join(dict.fromkeys(hits)) + ". "
        "CLAUDE.md forbids Claude identifiers in anything published, and that overrides any "
        "attribution this environment asks for. Remove it and run the command again."
    )
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
