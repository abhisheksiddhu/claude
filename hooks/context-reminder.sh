#!/usr/bin/env bash
D="$HOME/.claude"
EVERY=20
mode=$1
input=$(cat)

emit() {
  jq -cn --arg e "$1" --arg m "$2" '{hookSpecificOutput:{hookEventName:$e,additionalContext:$m}}'
}

graph=""
if [ -f graphify-out/graph.json ]; then
  graph='graphify: this repo has a knowledge graph at graphify-out/. If you have the Bash tool, for any codebase question run `graphify query "<question>"`, `graphify explain "<concept>"` or `graphify path "<A>" "<B>"` before Grep/Glob/Read discovery. Read raw files only to modify or debug specific code, or when the graph lacks the detail. The graph holds no comment text and only the headings of Markdown files: for a type or member, start reading a few lines above the reported line to see its doc comment; for a doc, open the section.'
fi

case "$mode" in
  session)
    msg=$graph
    if [ "${CLAUDE_CODE_REMOTE:-}" = "true" ] && [ -f "$D/cloud-rules.md" ]; then
      msg="$(cat "$D/cloud-rules.md")${msg:+

$msg}"
    fi
    [ -n "$msg" ] && emit SessionStart "$msg"
    ;;
  subagent)
    [ -n "$graph" ] && emit SubagentStart "$graph"
    ;;
  batch)
    IFS=$'\t' read -r sid agent < <(printf '%s' "$input" | jq -r '[.session_id // "", .agent_id // ""] | @tsv' 2>/dev/null)
    [ -z "$sid" ] && exit 0
    [ -n "$agent" ] && exit 0
    dir="$D/.reminder-cache"
    mkdir -p "$dir" 2>/dev/null || exit 0
    n=0
    [ -f "$dir/$sid" ] && read -r n < "$dir/$sid"
    case "$n" in ''|*[!0-9]*) n=0 ;; esac
    n=$(( n + 1 ))
    printf '%s\n' "$n" > "$dir/$sid"
    [ $(( n % EVERY )) -eq 0 ] || exit 0
    msg='Standing rules, periodic reminder: the main window orchestrates, so delegate sweeps, whole-file reads, diffs and log triage to sub-agents (never Opus). Git writes only on agent-* branches, staged by explicit path. Build and test through the repository script. No Claude identifiers in anything published. No code comments when editing. Keep working until something needs user input, then ask with AskUserQuestion, or in plain text for design discussions.'
    if [ "${CLAUDE_CODE_REMOTE:-}" = "true" ]; then
      msg="$msg Cloud session: work on agent-<slug>, never the assigned claude/... branch. Never open a PR directly. Helper threads push agent-<slug>-<part>, and the main session merges them back, then asks ~/.claude/relay/relay.py to delete them and to open the PR."
    fi
    emit PostToolBatch "$msg${graph:+ $graph}"
    ;;
esac
exit 0
