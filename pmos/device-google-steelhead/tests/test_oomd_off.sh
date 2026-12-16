#!/usr/bin/env bash
# needs: docker  (tools/dev/test-shell.sh runs it in the docker lane, `just test-sh-docker`)
# Tests for r110: systemd-oomd stays off (and, sharing the container, the
# r113 resize-rootfs link and the r137 brcmfmac conf), on a fresh image AND on a box upgraded
# in the field.
#
# Why three mechanisms are needed, and so three things are checked:
#   * 20-nexusq-oomd-off.preset decides every later `systemctl preset` pass — but
#     only if it sorts before 90-systemd.preset, which enables oomd;
#   * .post-install removes the enable links systemd's own configure already made
#     before the preset existed (a fresh image);
#   * .post-upgrade reaches a box that took an earlier image, where oomd is
#     enabled and running and neither of the above ever runs.
#
# .post-upgrade uses absolute paths (it runs as root on the device), so its cases
# run in a throwaway container playing the device, like test_access_migration.sh.
#
# Usage: pmos/device-google-steelhead/tests/test_oomd_off.sh
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PKGDIR="$HERE/.."
command -v docker >/dev/null || { echo "docker required" >&2; exit 2; }

PASS=0; FAIL=0
check() {  # check <name> <output> <expected-marker>
    # A here-string, not a pipe: under pipefail, grep -q quitting at the first
    # match SIGPIPEs a printf still writing a large output, and the check fails.
    if grep -q -e "$3" <<<"$2"; then
        PASS=$((PASS+1)); printf '  \033[32mPASS\033[0m  %s\n' "$1"
    else
        FAIL=$((FAIL+1)); printf '  \033[31mFAIL\033[0m  %s\n' "$1"
        printf '%s\n' "$2" | sed 's/^/        /'
    fi
}

run_case() {  # run_case <script-body>
    docker run --rm -i \
        -v "$PKGDIR/device-google-steelhead.post-upgrade":/post:ro \
        alpine:3.21 sh -s <<EOF
set -u
$1
EOF
}

# A box as an earlier image left it: oomd's three enable links, plus an
# unrelated enabled unit that must survive untouched.
ENABLED='
mkdir -p /etc/systemd/system/multi-user.target.wants /etc/systemd/system/sockets.target.wants
ln -s /usr/lib/systemd/system/systemd-oomd.service /etc/systemd/system/multi-user.target.wants/systemd-oomd.service
ln -s /usr/lib/systemd/system/systemd-oomd.socket  /etc/systemd/system/sockets.target.wants/systemd-oomd.socket
ln -s /usr/lib/systemd/system/systemd-oomd.service /etc/systemd/system/dbus-org.freedesktop.oom1.service
ln -s /usr/lib/systemd/system/sshd.service         /etc/systemd/system/multi-user.target.wants/sshd.service
'
LEFT='
n=0
for f in /etc/systemd/system/multi-user.target.wants/systemd-oomd.service \
         /etc/systemd/system/sockets.target.wants/systemd-oomd.socket \
         /etc/systemd/system/dbus-org.freedesktop.oom1.service; do
    [ -L "$f" ] && { echo "STILL $f"; n=$((n+1)); }
done
echo "oomd-links-left $n"
[ -L /etc/systemd/system/multi-user.target.wants/sshd.service ] && echo SSHD-KEPT
'

echo "=== 1. the preset wins over 90-systemd.preset ==="
P="$PKGDIR/20-nexusq-oomd-off.preset"
first=$(printf '%s\n' "$(basename "$P")" 90-systemd.preset | LC_ALL=C sort | head -1)
check "sorts before 90-systemd.preset (first match wins)" "$first" "^20-nexusq-oomd-off.preset$"
rules=$(grep -vE '^\s*(#|$)' "$P")
check "disables the service" "$rules" "^disable systemd-oomd.service$"
check "disables the socket" "$rules" "^disable systemd-oomd.socket$"
AB=$(cat "$PKGDIR/APKBUILD")
check "is in the APKBUILD's source list" "$AB" "^	20-nexusq-oomd-off.preset$"
check "is installed into system-preset" "$AB" \
    '"$pkgdir"/usr/lib/systemd/system-preset/20-nexusq-oomd-off.preset'
check "has a checksum entry" "$AB" "^SKIP  20-nexusq-oomd-off.preset$"

echo "=== 1b. systemd's ManagedOOM defaults are shadowed, or oomd comes back ==="
# PID 1 turns ManagedOOMMemoryPressure=kill (systemd's 10-oomd-defaults.conf on
# user@.service, -.slice, system.slice) into Wants=systemd-oomd.service: disabled
# or not, the first user session started it again (cottage Q, device r110).
for d in 'user@.service.d' '-.slice.d' 'system.slice.d'; do
    check "APKBUILD shadows $d/10-oomd-defaults.conf" "$AB" \
        "^	for _d in \"user@.service.d\" \"-.slice.d\" \"system.slice.d\"; do\$"
done
check "each shadow is a /dev/null symlink in /etc" "$AB" \
    'ln -sf /dev/null "\$pkgdir/etc/systemd/system/\$_d/10-oomd-defaults.conf"'

echo "=== 2. a fresh image: .post-install removes all three enable links ==="
pi=$(cat "$PKGDIR/device-google-steelhead.post-install")
for l in multi-user.target.wants/systemd-oomd.service \
         sockets.target.wants/systemd-oomd.socket \
         dbus-org.freedesktop.oom1.service; do
    check "post-install removes $l" "$pi" "/etc/systemd/system/$l"
done

echo "=== 3. an upgrade outside a booted systemd removes the links by hand ==="
out=$(run_case "$ENABLED
sh /post; echo \"rc \$?\"
$LEFT")
check "exits 0" "$out" "^rc 0$"
check "all three oomd links gone" "$out" "oomd-links-left 0"
check "an unrelated enabled unit is untouched" "$out" "SSHD-KEPT"

echo "=== 4. an upgrade on a live box asks systemd: disable --now, both units ==="
out=$(run_case "$ENABLED
mkdir -p /run/systemd/system /fakebin
printf '#!/bin/sh\necho \"\$*\" >> /tmp/systemctl.log\n' > /fakebin/systemctl
chmod +x /fakebin/systemctl
PATH=/fakebin:\$PATH sh /post; echo \"rc \$?\"
cat /tmp/systemctl.log")
check "exits 0" "$out" "^rc 0$"
check "reloads PID 1 first, so the /etc drop-in shadows take effect" "$out" \
    "^daemon-reload$"
check "calls disable --now on the service and the socket" "$out" \
    "^disable --now systemd-oomd.service systemd-oomd.socket$"
check "in that order" "$(printf '%s\n' "$out" | grep -E '^(daemon-reload|disable)' | head -1)" \
    "^daemon-reload$"

echo "=== 5. a failing systemctl never fails the upgrade ==="
out=$(run_case "$ENABLED
mkdir -p /run/systemd/system /fakebin
printf '#!/bin/sh\nexit 1\n' > /fakebin/systemctl
chmod +x /fakebin/systemctl
PATH=/fakebin:\$PATH sh /post 2>&1; echo \"rc \$?\"")
check "exits 0" "$out" "^rc 0$"
check "says so on stderr" "$out" "could not disable systemd-oomd"

echo "=== 6. idempotent: a box with oomd already off is a clean no-op ==="
out=$(run_case "
sh /post; echo \"rc1 \$?\"
sh /post; echo \"rc2 \$?\"")
check "first run exits 0" "$out" "^rc1 0$"
check "second run exits 0" "$out" "^rc2 0$"

echo "=== 7. the first-boot unit's link: apk's .apk-new replaces the preset's ==="
# (Kept in this file because it is the same script and the same container.)
out=$(run_case "
mkdir -p /etc/systemd/system/sysinit.target.wants
ln -s /etc/systemd/system/nexusq-resize-rootfs.service /etc/systemd/system/sysinit.target.wants/nexusq-resize-rootfs.service
ln -s ../nexusq-resize-rootfs.service /etc/systemd/system/sysinit.target.wants/nexusq-resize-rootfs.service.apk-new
sh /post; echo \"rc \$?\"
ls /etc/systemd/system/sysinit.target.wants/
echo \"target \$(readlink /etc/systemd/system/sysinit.target.wants/nexusq-resize-rootfs.service)\"")
check "exits 0" "$out" "^rc 0$"
check "no .apk-new left for systemd to trip over" "$(printf '%s' "$out" | grep -c 'apk-new' || true)" "^0$"
check "the link is the package's" "$out" "^target ../nexusq-resize-rootfs.service$"

echo "=== 8. r137: brcmfmac-no-p2p.conf left as .apk-new is taken (FWSUP off) ==="
# A hand-edited copy makes apk keep the old file (feature_disable=16) and set the
# package's aside; without FWSUP off the unit has no Wi-Fi after the reboot.
out=$(run_case "
mkdir -p /etc/modprobe.d
echo 'options brcmfmac feature_disable=16 # edited' > /etc/modprobe.d/brcmfmac-no-p2p.conf
echo 'options brcmfmac feature_disable=8208' > /etc/modprobe.d/brcmfmac-no-p2p.conf.apk-new
sh /post; echo \"rc \$?\"
ls /etc/modprobe.d/
cat /etc/modprobe.d/brcmfmac-no-p2p.conf")
check "exits 0" "$out" "^rc 0$"
check "no .apk-new left" "$(printf '%s' "$out" | grep -c 'apk-new' || true)" "^0$"
check "the package's value is in place" "$out" "^options brcmfmac feature_disable=8208$"
out=$(run_case "
mkdir -p /etc/modprobe.d
echo 'options brcmfmac feature_disable=8208' > /etc/modprobe.d/brcmfmac-no-p2p.conf
sh /post; echo \"rc \$?\"
cat /etc/modprobe.d/brcmfmac-no-p2p.conf")
check "without .apk-new: exits 0" "$out" "^rc 0$"
check "without .apk-new: the file is untouched" "$out" "^options brcmfmac feature_disable=8208$"

echo "=== 9. r139: avahi's allow-interfaces=wlan0 is widened to eth0 (GitHub #11) ==="
out=$(run_case "
mkdir -p /etc/avahi
printf '[server]\\nallow-interfaces=wlan0\\nuse-ipv6=no\\n' > /etc/avahi/avahi-daemon.conf
sh /post; echo \"rc \$?\"
cat /etc/avahi/avahi-daemon.conf")
check "exits 0" "$out" "^rc 0$"
check "the older units' line is widened" "$out" "^allow-interfaces=wlan0,eth0$"
check "the rest of the file is kept" "$out" "^use-ipv6=no$"
out=$(run_case "
mkdir -p /etc/avahi
printf '[server]\\nallow-interfaces=wlan0,br0\\n' > /etc/avahi/avahi-daemon.conf
sh /post; echo \"rc \$?\"
cat /etc/avahi/avahi-daemon.conf")
check "a hand-chosen value: exits 0" "$out" "^rc 0$"
check "a hand-chosen value is left alone" "$out" "^allow-interfaces=wlan0,br0$"
out=$(run_case "
mkdir -p /etc/avahi /run/systemd/system /fakebin
printf '[server]\\nallow-interfaces=wlan0\\n' > /etc/avahi/avahi-daemon.conf
printf '#!/bin/sh\\necho \"\$*\" >> /tmp/systemctl.log\\n' > /fakebin/systemctl
chmod +x /fakebin/systemctl
PATH=/fakebin:\$PATH sh /post; echo \"rc \$?\"
cat /tmp/systemctl.log")
check "on a live box: exits 0" "$out" "^rc 0$"
check "on a live box: avahi is restarted to read the new list" "$out" "^try-restart avahi-daemon.service$"
check "on a live box: nftables is reloaded for the new drop-ins" "$out" "^reload nftables.service$"
out=$(run_case "
mkdir -p /etc/avahi /run/systemd/system /fakebin
printf '[server]\\nallow-interfaces=wlan0\\n' > /etc/avahi/avahi-daemon.conf
printf '#!/bin/sh\\necho \"\$*\" >> /tmp/systemctl.log\\n[ \"\$1\" = is-active ] && exit 3\\nexit 0\\n' > /fakebin/systemctl
chmod +x /fakebin/systemctl
PATH=/fakebin:\$PATH sh /post; echo \"rc \$?\"
cat /tmp/systemctl.log")
check "nftables not running: exits 0" "$out" "^rc 0$"
check "nftables not running: no reload starts it" "$(printf '%s' "$out" | grep -c '^reload nftables' || true)" "^0$"

echo "=== 10. r140: the running Roon idle guard is restarted into the new script ==="
# The fake systemctl logs who asked: the user's manager answers only its user.
LIVE='
mkdir -p /run/systemd/system /run/user/10000/systemd /fakebin
apk add -q --no-progress setpriv socat >/dev/null 2>&1 || echo "NO SETPRIV"
adduser -D -u 10000 user
touch /tmp/systemctl.log; chmod 666 /tmp/systemctl.log
'
out=$(run_case "$LIVE
printf '#!/bin/sh\necho \"\$(id -u) \$XDG_RUNTIME_DIR \$*\" >> /tmp/systemctl.log\n' > /fakebin/systemctl
chmod +x /fakebin/systemctl
socat UNIX-LISTEN:/run/user/10000/systemd/private /dev/null & sleep 1
PATH=/fakebin:\$PATH sh /post; echo \"rc \$?\"
cat /tmp/systemctl.log")
check "exits 0" "$out" "^rc 0$"
check "the guard is try-restarted as the appliance user" "$out" \
    "^10000 /run/user/10000 --user try-restart nexusq-roon-idle.service$"
check "after a reload of the user's units" "$(printf '%s\n' "$out" | grep -e '--user' | head -1)" \
    "^10000 /run/user/10000 --user daemon-reload$"
out=$(run_case "$LIVE
printf '#!/bin/sh\nexit 1\n' > /fakebin/systemctl
chmod +x /fakebin/systemctl
socat UNIX-LISTEN:/run/user/10000/systemd/private /dev/null & sleep 1
PATH=/fakebin:\$PATH sh /post 2>&1; echo \"rc \$?\"")
check "a failing restart does not fail the upgrade" "$out" "^rc 0$"
check "and says so" "$out" "could not restart the Roon idle guard"
out=$(run_case "$LIVE
printf '#!/bin/sh\necho \"\$*\" >> /tmp/systemctl.log\n' > /fakebin/systemctl
chmod +x /fakebin/systemctl
PATH=/fakebin:\$PATH sh /post 2>&1; echo \"rc \$?\"
cat /tmp/systemctl.log")
check "no user manager running: exits 0" "$out" "^rc 0$"
check "no user manager running: nothing is asked of it" \
    "$(printf '%s' "$out" | grep -c -e '--user' || true)" "^0$"

echo
echo "================ $PASS passed, $FAIL failed ================"
[ "$FAIL" -eq 0 ]
