#!/usr/bin/env bash
# Stop: when code changed since the last green run, run the fast lane —
# `just check-affected` when the justfile has it (the lane narrowed to what a
# change reaches; see the harness CHANGELOG, 11), else `just check`.
#
# This repo has no `check-affected`: its components (userspace daemons, pmos
# packages, scripts, the companion app) name each other in code, packaging
# and tests, so what a change reaches is the whole repo.
#
# Runs in the background (`asyncRewake` in settings.json, harness 17): the
# reply is handed back at once and the check never holds the person up. A
# green run says nothing. A red one exits 2, and Claude Code wakes Claude with
# the tail of the log on stderr, so it fixes the failure in a turn of its own.
#
# Because nothing waits for it any more, three things the blocking gate got
# for free are done here:
#   * superseded runs — a turn that ends while an older check still runs on
#     an earlier state of the tree stops that check (its whole process
#     group) and starts its own; a turn that ends on the state already being
#     checked leaves that run alone and exits;
#   * no loop — a failure is reported once per state of the tree: a woken
#     turn that changes nothing ends quietly, and after MAX_WAKES red states
#     in a row the last report tells Claude to stop and tell the person; from
#     then on it is silent until a green run;
#   * no orphans — when Claude Code kills the hook (timeout, session end) the
#     check's process group goes with it.
#
# Skipped while background agents of this session are still working
# (`background_tasks` in the hook input: a subagent, teammate or workflow):
# their half-finished edits would fail the check and spend minutes of CPU on
# every turn. The turn in which the last of them reports back ends with an
# empty list, and the check runs then.
set -uo pipefail

MAX_WAKES=3

busy="$(python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
except ValueError:
    data = {}
tasks = data.get("background_tasks") or []
print(sum(1 for t in tasks if isinstance(t, dict) and t.get("type") in ("subagent", "teammate", "workflow")))
')"
[[ "${busy:-0}" -gt 0 ]] && exit 0
cd "${CLAUDE_PROJECT_DIR:?}" || exit 1

# What `just check` covers; a change to docs alone does not run it.
paths=(userspace pmos scripts tools tests companion/app/lib companion/app/test companion/app/tool
  companion/app/android companion/app/pubspec.yaml companion/app/analysis_options.yaml
  docker-build.sh build-and-flash.sh make-bootimg.py raw2simg.py
  justfile lefthook.yml ruff.toml .editorconfig .shellcheckrc)
# Before the first commit there is no HEAD: compare with the empty tree.
base="$(git rev-parse -q --verify HEAD)" || base="$(git hash-object -t tree /dev/null)"
# A git failure must not read as "nothing changed": run the check, uncached.
if ! diff="$(git diff "$base" --binary -- "${paths[@]}")" ||
  ! untracked="$(git ls-files --others --exclude-standard -- "${paths[@]}")"; then
  diff="" untracked="" base=""
fi
[[ -n "$base" && -z "$diff" && -z "$untracked" ]] && exit 0

fingerprint="$(
  {
    echo "$base"
    printf '%s' "$diff"
    while IFS= read -r f; do [[ -f "$f" ]] && { echo "== $f"; cat "$f"; }; done <<<"$untracked"
  } | shasum -a 256 | cut -d' ' -f1
)"
gitdir="$(git rev-parse --absolute-git-dir)" || exit 1
stamp="$gitdir/claude-check-green"
[[ -n "$base" && -f "$stamp" && "$(cat "$stamp")" == "$fingerprint" ]] && exit 0

state="$gitdir/claude-check"
mkdir -p "$state" || exit 1
# A red state already reported: the woken turn changed nothing that matters.
reported="$(cat "$state/reported" 2>/dev/null)"
[[ -n "$base" && "${reported%% *}" == "$fingerprint" ]] && exit 0

alive() { [[ "$1" =~ ^[0-9]+$ ]] && kill -0 -- "-$1" 2>/dev/null; }

# Claim the slot. `mkdir` is the lock: two turns ending together must not both
# decide that nobody is checking.
for _ in $(seq 50); do mkdir "$state/lock" 2>/dev/null && break; sleep 0.1; done
[[ -d "$state/lock" ]] || exit 0
read -r cur_fp cur_pgid 2>/dev/null <"$state/current" || cur_fp="" cur_pgid=""
if [[ -n "$base" && "$cur_fp" == "$fingerprint" ]] && alive "$cur_pgid"; then
  rmdir "$state/lock"
  exit 0 # that run checks exactly this state and will report it
fi
# Take the slot before stopping the older run, so that it wakes to find
# itself superseded and stays quiet.
echo "$fingerprint starting" >"$state/current"
alive "$cur_pgid" && kill -TERM -- "-$cur_pgid" 2>/dev/null

recipe=check
just --show check-affected >/dev/null 2>&1 && recipe=check-affected
log="$(mktemp "${TMPDIR:-/tmp}/check.XXXXXX")"
# Its own session, so the whole tree can be stopped by its process group.
python3 -c 'import os, sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])' \
  just "$recipe" >"$log" 2>&1 </dev/null &
pgid=$!
echo "$fingerprint $pgid" >"$state/current"
rmdir "$state/lock"
trap 'kill -TERM -- "-$pgid" 2>/dev/null; exit 1' TERM INT HUP

wait "$pgid"
rc=$?
trap - TERM INT HUP

# Superseded while it ran: a newer turn owns the slot and will report.
read -r cur_fp cur_pgid 2>/dev/null <"$state/current" || cur_fp="" cur_pgid=""
if [[ "$cur_fp $cur_pgid" != "$fingerprint $pgid" ]]; then
  rm -f "$log"
  exit 0
fi
rm -f "$state/current"

if ((rc == 0)); then
  [[ -n "$base" ]] && echo "$fingerprint" >"$stamp"
  rm -f "$log" "$state/reported"
  exit 0
fi

wakes=$((${reported#* } + 0))
[[ -z "$reported" ]] && wakes=0
((wakes >= MAX_WAKES)) && exit 0 # already told to stop and hand it to the person
wakes=$((wakes + 1))
echo "$fingerprint $wakes" >"$state/reported"
{
  echo "\`just $recipe\` (run in the background after your last reply) fails on the current changes (full log: $log)."
  if ((wakes >= MAX_WAKES)); then
    echo "This is the ${wakes}th red check in a row and the last automatic report: unless the fix is obvious, stop and tell the user what fails and why."
  else
    echo "Fix it, then finish."
  fi
  tail -n 60 "$log"
} >&2
exit 2
