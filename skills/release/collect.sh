#!/usr/bin/env bash
# Read-only release-context collector for the /release skill.
# Gathers everything needed to write a promotion commit message in ONE invocation:
# target/version detection, the changeset with authors, full bodies, file-stat for
# bodyless commits, and the last release-* commits as a format reference.
# Fetches, then only reads - never commits, stages, tags, merges, or pushes. Safe to pre-approve.
#
# Usage: bash collect.sh [target-ref]
#   target-ref optional; auto-detected (uat if it exists, else main) when omitted.
#   Run it on the dev-* branch being promoted. Branch names resolve to their origin copy,
#   since the local one may be stale.

set -euo pipefail

branch=$(git rev-parse --abbrev-ref HEAD)
case "$branch" in
  dev-*) version=${branch#dev-} ;;
  *) echo "ERROR: on '$branch', a release is promoted from a dev-* branch. Check one out and run again." >&2; exit 1 ;;
esac

GIT_TERMINAL_PROMPT=0 git fetch --quiet --prune origin || echo "WARNING: fetch failed, refs may be stale" >&2

has() { git show-ref --verify --quiet "$1"; }

target=${1:-}
if [ -z "$target" ]; then
  if has refs/remotes/origin/uat || { ! has refs/remotes/origin/main && has refs/heads/uat; }; then
    target=uat
  else
    target=main
  fi
fi
if has "refs/remotes/origin/$target"; then
  target=origin/$target
fi

source=HEAD
if has "refs/remotes/origin/$branch"; then
  source=origin/$branch
  unpushed=$(git rev-list --count "$source..HEAD")
  [ "$unpushed" -eq 0 ] || echo "WARNING: $unpushed local commit(s) on $branch are not on $source and are left out" >&2
fi

range="$target..$source"

echo "===== META ====="
echo "branch=$branch"
echo "version=$version"
echo "source=$source"
echo "target=$target"
echo "count=$(git rev-list --count "$range")"

echo
echo "===== CHANGESET (author, subject; newest first) ====="
git log "$range" --no-merges --format='%h%x09%an%x09%s'

echo
echo "===== FULL BODIES (oldest first) ====="
git log "$range" --no-merges --reverse --format='----- %h %s -----%n%b'

echo
echo "===== BODYLESS COMMITS - FILE STAT (resolve their module from files) ====="
for h in $(git log "$range" --no-merges --format='%h'); do
  if [ -z "$(git log -1 --format='%b' "$h" | tr -d '[:space:]')" ]; then
    echo "----- $h $(git log -1 --format='%s' "$h") -----"
    git show --stat=400,300 --format='' "$h" | grep -E '\|' || true
  fi
done

echo
echo "===== FORMAT REFERENCE - last 3 release-* commits on $target ====="
git log "$target" --first-parent --grep '^release-' -3 --format='----- %h -----%n%B'
