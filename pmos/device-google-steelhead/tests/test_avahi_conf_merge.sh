#!/usr/bin/env bash
# The trigger takes a new avahi-daemon.conf and carries our interface list into
# it (r143); until then every avahi upgrade left `.apk-new` beside an old file.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PASS=0; FAIL=0
check() {  # check <name> <got> <want>
    if [ "$2" = "$3" ]; then PASS=$((PASS+1)); echo "  PASS  $1"
    else FAIL=$((FAIL+1)); echo "  FAIL  $1: got '$2', want '$3'"; fi
}
mode() { stat -c %a "$1" 2>/dev/null || stat -f %Lp "$1"; }  # GNU and busybox, else BSD (macOS)
new() {  # new <old file> <new file>: a fresh box, then the trigger
    d=$(mktemp -d); c=$d/avahi-daemon.conf
    printf '%b' "$1" > "$c"; [ -z "$2" ] || printf '%b' "$2" > "$c.apk-new"
    # Never the host's own systemctl: the trigger restarts avahi where systemd runs.
    mkdir "$d.bin"; printf '#!/bin/sh\necho "$*" >> "%s/calls"\n' "$d.bin" > "$d.bin/systemctl"
    chmod +x "$d.bin/systemctl"; touch "$d.bin/calls"
    PATH="$d.bin:$PATH" NQ_SYSTEMD_RUN=$SYSTEMD NQ_AVAHI_CONF=$c NQ_STATE_DIR=$d/state sh "$HERE/../device-google-steelhead.trigger" > "$d/out" 2>&1
    check "exits 0" "$?" 0
}
SYSTEMD=/  # a directory that exists: systemd is running
OLD='[server]\nallow-interfaces=wlan0,eth0\nuse-ipv6=no\n'

echo "=== a new version beside our edited file ==="
new "$OLD" '# 0.9\n[server]\n#allow-interfaces=eth0\nuse-ipv6=yes\n[wide-area]\nx=y\n'
check "the new file, with our list" "$(cat "$c")" "$(printf '# 0.9\n[server]\nallow-interfaces=wlan0,eth0\n#allow-interfaces=eth0\nuse-ipv6=yes\n[wide-area]\nx=y')"
check "no .apk-new left" "$(cd "$d" && echo *)" "avahi-daemon.conf out state"
check "the replaced file is kept" "$(cat "$d/state/avahi-daemon.conf.old")" "$(printf '%b' "$OLD")"
check "avahi is restarted" "$(cat "$d.bin/calls")" "try-restart avahi-daemon.service"
check "the log names the kept copy" "$(grep -c 'avahi-daemon.conf.old' "$d/out")" 1
check "world-readable" "$(mode "$c")" 644
rm -rf "$d" "$d.bin"

echo "=== a hand-chosen list is carried over ==="
new '[server]\nallow-interfaces=wlan0,br0\n' '[server]\nallow-interfaces=eth9\n'
check "the hand-chosen list, once" "$(cat "$c")" "$(printf '[server]\nallow-interfaces=wlan0,br0')"
rm -rf "$d" "$d.bin"

echo "=== a new file without [server]: nothing is replaced ==="
new "$OLD" '[other]\n'
check "the old file stays" "$(cat "$c")" "$(printf '%b' "$OLD")"
check ".apk-new stays, no temp file" "$(cd "$d" && echo *)" "avahi-daemon.conf avahi-daemon.conf.apk-new out"
rm -rf "$d" "$d.bin"

echo "=== nothing to merge ==="
new "$OLD" ''
check "the file is untouched" "$(cat "$c")" "$(printf '%b' "$OLD")"
check "avahi is not restarted" "$(cat "$d.bin/calls")" ""
rm -rf "$d" "$d.bin"
new '[server]\n' '[server]\nnew=1\n'
check "a file without a list is not merged" "$(cat "$c")" "[server]"
rm -rf "$d" "$d.bin"

echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
