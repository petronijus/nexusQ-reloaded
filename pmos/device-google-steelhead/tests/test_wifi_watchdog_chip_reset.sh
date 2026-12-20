#!/usr/bin/env bash
# nexusq-wifi-watchdog's chip reset takes wlan0 down before it unloads brcmfmac.
# Unloading under a live connection left five `bus is down` / `wsec_key error` /
# `xmit rejected` lines in the kernel log (2026-12-04). Runs the script's own
# chip_reset() with every command it calls replaced by a recorder.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
for c in nmcli ip modprobe sleep; do
    printf '#!/bin/sh\necho "%s $*" >> "%s/calls"\n' "$c" "$work" > "$work/$c"; chmod +x "$work/$c"
done
{
    echo 'IFACE=lo; mmc_host_of() { echo no-such-host; }; connect_wlan() { echo yes; }'
    sed -n '/^chip_reset() {/,/^}/p' "$HERE/../nexusq-wifi-watchdog"
    echo chip_reset
} > "$work/run.sh"
out=$(PATH="$work:$PATH" sh "$work/run.sh")
got=$(grep -v '^sleep' "$work/calls")
want='nmcli device disconnect lo
ip link set lo down
modprobe -r brcmfmac_wcc brcmfmac
modprobe brcmfmac'
if [ "$out" = yes ] && [ "$got" = "$want" ]; then echo "PASS wlan0 goes down before the driver"; exit 0; fi
echo "FAIL out='$out', calls:"; printf '%s\n' "$got"; exit 1
