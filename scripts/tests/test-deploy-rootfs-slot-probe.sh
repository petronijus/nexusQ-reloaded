#!/usr/bin/env bash
# deploy-rootfs-slot.sh's come-back check: a unit that answers and refuses our
# key (a public image has none) is back, not dead. Runs the script's own probe()
# against a fake ssh.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
PASS=0; FAIL=0
eval "$(sed -n '/^probe() {/,/^}/p' "$HERE/../deploy-rootfs-slot.sh")"
cat > "$work/ssh" <<'S'
#!/bin/sh
case "$*" in *BatchMode=yes*) ;; *) echo "would prompt" >&2; exit 255 ;; esac
[ -z "$FAKE_ERR" ] || { echo "$FAKE_ERR" >&2; exit 255; }
S
chmod +x "$work/ssh"
# shellcheck disable=SC2034  # probe() reads it
SSH=("$work/ssh" -o ConnectTimeout=1 root@unit)
check() {  # check <name> <what ssh prints> <expected>
    local got; got=$(FAKE_ERR="$2" probe)
    if [ "$got" = "$3" ]; then PASS=$((PASS+1)); echo "  PASS  $1"
    else FAIL=$((FAIL+1)); echo "  FAIL  $1: got '$got', want '$3'"; fi
}
check "a login that works is up" "" up
check "a refused key is locked" "root@unit: Permission denied (publickey,password)." locked
check "a changed host key is a stranger" "Host key verification failed." stranger
check "no route is down" "ssh: connect to host unit port 22: No route to host" down
check "sshd not up yet is down" "ssh: connect to host unit port 22: Connection refused" down
echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
