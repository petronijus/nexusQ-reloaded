#!/usr/bin/env bash
# shellcheck disable=SC2034  # check() evals its quoted conditions, which read $out, $rc and the fixtures
# needs: docker  (tools/dev/test-shell.sh runs it in the docker lane, `just test-sh-docker`)
# Tests for `nq-kernel-ota personalize` (nexusq-kernel-ota r8, 2026-09-26): one
# generic boot image, every unit its own WiFi MAC and BT address.
#
# What is being protected: the release boot image carries the Prague Q's
# addresses, so before this every unit flashed from a release came up as the
# Prague Q on both radios. personalize must give each unit an identity that is
# its own and stable -- the persist store's record, else what its slot already
# carries if that is not the generic one, else the generic one only on the
# Prague Q itself, else derived from its eMMC CID -- and change a boot slot only
# through the trial slot, with the repack proven to differ from the booted image
# in the identity alone, and promoted only when the running kernel reports it.
#
# BusyBox sha256sum/stat like the unit: off Linux this re-runs inside Alpine.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
if [ "$(uname -s)" != Linux ] && [ -z "${NQ_TEST_IN_CONTAINER:-}" ]; then
    command -v docker >/dev/null || { echo "docker required off Linux" >&2; exit 2; }
    exec docker run --rm -e NQ_TEST_IN_CONTAINER=1 \
        -v "$HERE/../../..:/repo:ro" alpine:3.21 sh -c \
        'apk add -q bash python3 flock >/dev/null 2>&1 && bash /repo/pmos/nexusq-kernel-ota/tests/test_personalize.sh'
fi
TOOL="$HERE/../../../userspace/nexusq-kernel-ota/nq-kernel-ota"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok()   { PASS=$((PASS+1)); printf '  PASS  %s\n' "$1"; }
bad()  { FAIL=$((FAIL+1)); printf '  FAIL  %s\n' "$1"; }
check() { if eval "$1"; then ok "$2"; else bad "$2"; fi; }

# mkdtb <out> <wifi-hex> <bt-hex-as-stored> [extra]  — a minimal but valid FDT
# with the two identity properties in different nodes plus a decoy `mac-address`
# on an ethernet node (the identity is local-mac-address; mac-address is never touched).
#   extra=dup     -> a second local-mac-address elsewhere (ambiguous)
#   extra=nomac   -> no local-mac-address at all
mkdtb() {
python3 - "$@" <<'EOF'
import struct, sys
out, wifi, bt, extra = sys.argv[1], bytes.fromhex(sys.argv[2]), bytes.fromhex(sys.argv[3]), (sys.argv[4] if len(sys.argv) > 4 else "")
eth = bytes.fromhex(sys.argv[5]) if len(sys.argv) > 5 else None
strings = bytearray(); soff = {}
def s(name):
    if name not in soff:
        soff[name] = len(strings); strings.extend(name.encode() + b"\0")
    return soff[name]
st = bytearray()
def begin(n):
    st.extend(struct.pack(">I", 1)); b = n.encode() + b"\0"; st.extend(b + b"\0" * ((4 - len(b) % 4) % 4))
def end(): st.extend(struct.pack(">I", 2))
def prop(n, v):
    st.extend(struct.pack(">III", 3, len(v), s(n))); st.extend(v + b"\0" * ((4 - len(v) % 4) % 4))
begin(""); prop("compatible", b"google,steelhead\0")
begin("ethernet@1"); prop("mac-address", bytes.fromhex("0200deadbeef"))
if eth: prop("local-mac-address", eth)
end()
begin("mmc@0"); begin("wifi@1")
if extra != "nomac": prop("local-mac-address", wifi)
prop("status", b"okay\0"); end(); end()
begin("serial@2"); begin("bluetooth"); prop("local-bd-address", bt); end(); end()
if extra == "dup":
    begin("wifi-decoy"); prop("local-mac-address", wifi); end()
st.extend(struct.pack(">I", 4))  # a NOP, the walker must skip it
end(); st.extend(struct.pack(">I", 9))
hdr = 40; rsv = b"\0" * 16
off_struct = hdr + len(rsv); off_strings = off_struct + len(st)
total = off_strings + len(strings)
blob = struct.pack(">10I", 0xd00dfeed, total, off_struct, off_strings, hdr, 17, 16, 0, len(strings), len(st)) + rsv + bytes(st) + bytes(strings)
open(out, "wb").write(blob)
EOF
}

# A fake zImage that contains the DECOY magic with a nonsense totalsize, the way
# the real compressed kernel happens to. The tool must skip it.
python3 - "$T/zImage" <<'EOF'
import sys, struct
z = bytearray(b"\x7fELF-not-really" * 64)
z[100:108] = b"\xd0\x0d\xfe\xed" + struct.pack(">I", 204 * 1024 * 1024)   # decoy: 204 MB
open(sys.argv[1], "wb").write(bytes(z))
EOF
printf 'CONFIG_CMDLINE="console=ttyS2,115200 root=/dev/mmcblk0p13"\n' > "$T/config"
head -c 4096 /dev/urandom > "$T/ramdisk"


GEN_W=f88fca2048e1;  GEN_B=e54920ca8ff8        # the generic (Prague) identity, as stored
COTT_CID=1501004d4147344641258c0c1e662fbf      # the cottage Q's eMMC
OWNER_CID=1501004d414734464125ef8120a7ce45     # the Prague Q's eMMC
GENERIC="wifi=f8:8f:ca:20:48:e1 bt=f8:8f:ca:20:49:e5"
COTTAGE="wifi=f8:8f:ca:05:1f:11 bt=f8:8f:ca:73:ac:9c"

eval "$(sed -n '/^IDENTITY_GENERIC=/p;/^IDENTITY_GENERIC_ETH=/p;/^IDENTITY_OWNER_CID=/p' "$TOOL")"
eval "$(sed -n '/^# TESTABLE:derive_identity$/,/^}/p;/^# TESTABLE:wanted_identity$/,/^}/p;/^# TESTABLE:wanted_eth$/,/^}/p;/^# TESTABLE:derive_eth$/,/^}/p;/^# TESTABLE:strip_eth$/,/^strip_eth/p;/^# TESTABLE:device_info_eth$/,/^}/p' "$TOOL")"

# mkinfo <file> <body lines...>: a device_info partition as stock's U-Boot reads
# it -- "Info", a LE count, name=value lines -- padded like the real 512 KiB one.
mkinfo() {
python3 - "$@" <<'EOF'
import struct, sys
out, magic, lines = sys.argv[1], sys.argv[2].encode(), sys.argv[3:]
body = b"".join(l.encode() + b"\n" for l in lines)
open(out, "wb").write((magic + struct.pack("<I", len(lines)) + body).ljust(8192, b"\0"))
EOF
}
FACTORY_E=f8:8f:ca:20:3e:97                    # the Prague Q's device_info, 2026-12-13

echo "=== derive_identity: deterministic, the factory OUI, from the eMMC CID ==="
d1=$(derive_identity $COTT_CID)
check '[ "$d1" = "wifi=f8:8f:ca:25:d6:20 bt=f8:8f:ca:98:61:73" ]' "the cottage CID gives what the unit itself computed (2026-09-26)"
check '[ "$(derive_identity $COTT_CID)" = "$d1" ]' "same CID, same identity"
check '[ "$(derive_identity $OWNER_CID)" != "$d1" ]' "another CID, another identity"

echo "=== wanted_identity: the radio rules, in order ==="
radios() { strip_eth "$(wanted_identity "$@")"; }
check '[ "$(radios "$COTTAGE" "$GENERIC" $COTT_CID)" = "$COTTAGE" ]' "a record in the store wins over everything (a full flash comes back as itself)"
check '[ "$(radios "" "$COTTAGE" $COTT_CID)" = "$COTTAGE" ]' "no record, slot already personal: kept (the cottage Q, no rename)"
check '[ "$(radios "" "$GENERIC" $OWNER_CID)" = "$GENERIC" ]' "no record, generic slot, and this IS its owner: kept (Prague)"
check '[ "$(radios "" "$GENERIC" $COTT_CID)" = "$d1" ]' "no record, generic slot, another unit: derived from its CID"
check '[ "$(radios "" "wifi=? bt=?" $COTT_CID)" = "$d1" ]' "a slot with no identity at all: derived"
check '[ "$(radios "" "$COTTAGE eth=f8:8f:ca:20:3e:97" $COTT_CID)" = "$COTTAGE" ]' "a slot that already pins eth: the radio rules do not change"

echo "=== device_info: the factory Ethernet MAC, read the way stock's U-Boot reads it ==="
mkinfo "$T/info" Info "androidboot.wifi_macaddr=f8:8f:ca:20:48:e1" "smsc95xx.mac_addr=F8:8F:CA:20:3E:97" \
       "board_steelhead_bluetooth.btaddr=f8:8f:ca:20:49:e5" "androidboot.serialno=TEST0000"
check '[ "$(device_info_eth "$T/info")" = "$FACTORY_E" ]' "the real layout: smsc95xx.mac_addr, lower-cased"
mkinfo "$T/info-bad" Infx "smsc95xx.mac_addr=f8:8f:ca:20:3e:97"
check '[ -z "$(device_info_eth "$T/info-bad")" ]' "no Info magic: nothing"
mkinfo "$T/info-mc" Info "smsc95xx.mac_addr=f9:8f:ca:20:3e:97"
check '[ -z "$(device_info_eth "$T/info-mc")" ]' "a multicast address: nothing (it would never work as a MAC)"
mkinfo "$T/info-short" Info "smsc95xx.mac_addr=f8:8f:ca:20:3e"
check '[ -z "$(device_info_eth "$T/info-short")" ]' "five bytes: nothing"
python3 -c "import struct,sys;open(sys.argv[1],'wb').write(b'Info'+struct.pack('<I',99)+b'smsc95xx.mac_addr=f8:8f:ca:20:3e:97\n')" "$T/info-n"
check '[ -z "$(device_info_eth "$T/info-n")" ]' "a count past stock's bound of 32: nothing"
check '[ -z "$(device_info_eth "$T/does-not-exist")" ]' "no partition: nothing, and no error"

echo "=== wanted_eth: the record, the factory, the slot's own, else derived ==="
de=$(derive_eth $COTT_CID)
check 'echo "$de" | grep >/dev/null "^f8:8f:ca:..:..:..$" && [ "$(derive_eth $COTT_CID)" = "$de" ] && [ "$(derive_eth $OWNER_CID)" != "$de" ]' "derive_eth: the factory OUI, deterministic, per CID"
check '[ "$(wanted_eth f8:8f:ca:00:00:01 "$GENERIC" $COTT_CID $FACTORY_E)" = "f8:8f:ca:00:00:01 record" ]' "a recorded eth wins over device_info"
check '[ "$(wanted_eth "" "$GENERIC" $COTT_CID $FACTORY_E)" = "$FACTORY_E device_info" ]' "no record: the factory value"
check '[ "$(wanted_eth "" "$COTTAGE eth=f8:8f:ca:20:39:aa" $COTT_CID "")" = "f8:8f:ca:20:39:aa boot-slot" ]' "no record, no device_info, the slot's own eth: kept"
check '[ "$(wanted_eth "" "$GENERIC eth=$IDENTITY_GENERIC_ETH" $OWNER_CID "")" = "$IDENTITY_GENERIC_ETH boot-slot" ]' "the apk's eth on the Prague Q itself: kept"
check '[ "$(wanted_eth "" "$GENERIC eth=$IDENTITY_GENERIC_ETH" $COTT_CID "")" = "$de derived" ]' "the apk's eth on another unit: never taken, derived"
check '[ "$(wanted_eth "" "$GENERIC" $COTT_CID "")" = "$de derived" ]' "nothing at all: derived from the CID"

# A synthetic boot slot, trial slot and everything personalize touches.
# promote prunes /lib/modules: never the host's own (it runs autopromote below)
mkdir -p "$T/bin" "$T/state" "$T/store/identity" "$T/dt/wifi" "$T/dt/bt" "$T/modules"; : > "$T/apkdb"
printf '#!/bin/sh\n[ "${1:-}" = -r ] && { echo 6.18.48-r17; exit 0; }\nexec /bin/uname "$@"\n' > "$T/bin/uname"; chmod +x "$T/bin/uname"
printf '#!/bin/sh\n[ "$1" = is-active ] && { echo active; exit 0; }\nexit 0\n' > "$T/bin/systemctl"; chmod +x "$T/bin/systemctl"
printf 'CONFIG_CMDLINE="console=ttyS2,115200 root=/dev/mmcblk0p13"\n' > "$T/config"
head -c 4096 /dev/urandom > "$T/ramdisk"
slot() {  # slot <wifi-hex> <bt-hex-stored> [eth-hex]: a fresh boot slot and an empty trial slot
    if [ -n "${3:-}" ]; then mkdtb "$T/s.dtb" "$1" "$2" "" "$3"; else mkdtb "$T/s.dtb" "$1" "$2"; fi
    sh "$TOOL" bootimg "$T/zImage" "$T/s.dtb" "$T/slotA" "$T/config" "$T/ramdisk" >/dev/null
    head -c 8388608 /dev/zero > "$T/slotB"; rm -f "$T/state/pending" "$T/store/identity/radio" "$T/store/identity/eth"
}
run() { PATH="$T/bin:$PATH" NQ_KOTA_BOOT_SLOT="$T/slotA" NQ_KOTA_TRIAL_SLOT="$T/slotB" \
        NQ_KOTA_STATE_DIR="$T/state" NQ_KOTA_PERSIST_MNT=/ NQ_KOTA_IDENTITY_RECORD="$T/store/identity/radio" \
        NQ_KOTA_IDENTITY_ETH_RECORD="$T/store/identity/eth" \
        NQ_KOTA_CID="$T/cid" NQ_KOTA_DT_ROOT="$T/dt" NQ_KOTA_DEVICE_INFO="$T/info" NQ_KOTA_HEALTH_WAIT_S=10 \
        NQ_KOTA_MODULES_DIR="$T/modules" NQ_KOTA_APK_DB="$T/apkdb" sh "$TOOL" "$@" 2>&1; }

echo "=== a release flashed onto another unit: its own identity, via the trial slot ==="
slot $GEN_W $GEN_B; echo $COTT_CID > "$T/cid"
out=$(run personalize --no-boot); rc=$?
check '[ $rc -eq 0 ]' "exit 0"
check 'echo "$out" | grep >/dev/null "all identity or header id"' "diffcheck passed: the repack is the booted image plus the identity"
# Outside the header's 20-byte SHA1 id (bytes 577..608 as cmp counts, which the
# random test ramdisk makes differ in 19 or 20 of them) exactly the 3+3 changed
# address bytes may differ -- deterministic, unlike the total.
nd=$(cmp -l "$T/slotA" "$T/slotB" 2>/dev/null | awk '$1 < 577 || $1 > 608' | wc -l | tr -d ' ')
check '[ "$nd" = 6 ]' "outside the header id exactly 6 bytes differ: 3 of the MAC, 3 of the BD address (got $nd)"
check '[ "$(sh "$TOOL" identity "$T/slotB")" = "$d1" ]' "the trial slot carries the derived identity"
check '[ "$(sh "$TOOL" identity "$T/slotA")" = "$GENERIC" ]' "the boot slot is untouched until the trial proves itself"
check '[ "$(awk "{print \$5}" "$T/state/pending" | tr , " ")" = "$d1" ]' "the pending marker names the identity autopromote must see"
check '[ "$(cat "$T/store/identity/radio")" = "$d1" ] && [ "$(cat "$T/store/identity/eth")" = "$FACTORY_E" ]' "and it is recorded in the store: the radios as before, eth in a file of its own"

echo "=== the unit the generic identity belongs to: nothing happens ==="
slot $GEN_W $GEN_B; echo $OWNER_CID > "$T/cid"
out=$(run personalize --no-boot)
check 'echo "$out" | grep >/dev/null "identity ok: $GENERIC"' "reports ok"
check '[ ! -f "$T/state/pending" ]' "stages nothing"
check '[ "$(cat "$T/store/identity/radio")" = "$GENERIC" ] && [ "$(cat "$T/store/identity/eth")" = "$FACTORY_E" ]' "records its identity"

echo "=== a unit personalised before this existed (the cottage Q): no rename ==="
slot f88fca051f11 9cac73ca8ff8; echo $COTT_CID > "$T/cid"
out=$(run personalize --no-boot)
check 'echo "$out" | grep >/dev/null "identity ok: $COTTAGE"' "keeps the identity its slot carries, not the CID-derived one"
check '[ "$(cat "$T/store/identity/radio")" = "$COTTAGE" ]' "and records it"

echo "=== a full flash of a unit the store remembers: back to its own ==="
slot $GEN_W $GEN_B; echo $COTT_CID > "$T/cid"; echo "$COTTAGE" > "$T/store/identity/radio"
out=$(run personalize --no-boot)
check '[ "$(sh "$TOOL" identity "$T/slotB")" = "$COTTAGE" ]' "stages the remembered identity, not a derived one"

echo "=== a trial already pending: waits ==="
slot $GEN_W $GEN_B; echo $COTT_CID > "$T/cid"; mkdir -p "$T/state"; echo x > "$T/state/pending"
out=$(run personalize --no-boot)
check 'echo "$out" | grep >/dev/null "a trial boot is pending"' "does not stage over it"

echo "=== autopromote: only when the RUNNING kernel reports the staged identity ==="
slot $GEN_W $GEN_B; echo $COTT_CID > "$T/cid"; run personalize --no-boot >/dev/null
dtprop() { printf "$(echo "$2" | sed 's/../\\x&/g')" > "$T/dt/$1"; }
dtprop wifi/local-mac-address $GEN_W; dtprop bt/local-bd-address $GEN_B      # still the old DTB
out=$(run autopromote); rc=$?
check 'echo "$out" | grep >/dev/null "the trial slot did NOT boot"' "old identity running: the trial did not boot"
check '[ -f "$T/state/pending" ] && [ "$(sh "$TOOL" identity "$T/slotA")" = "$GENERIC" ]' "nothing promoted, the marker stays"
w=$(echo "$d1" | sed 's/.*wifi=\([^ ]*\).*/\1/;s/://g'); b=$(echo "$d1" | sed 's/.*bt=\([^ ]*\).*/\1/;s/://g')
b_rev=$(echo "$b" | sed 's/\(..\)\(..\)\(..\)\(..\)\(..\)\(..\)/\6\5\4\3\2\1/')
dtprop wifi/local-mac-address "$w"; dtprop bt/local-bd-address "$b_rev"
out=$(run autopromote)
check 'echo "$out" | grep >/dev/null "running the staged kernel"' "new identity running: past the gate, on to the health check"
check 'echo "$out" | grep >/dev/null "healthy after 0s — promoting"' "and promoted WITHOUT a network (a fresh unit has none yet)"
check '[ ! -f "$T/state/pending" ] && [ "$(sh "$TOOL" identity "$T/slotA")" = "$d1" ]' "the boot slot now carries the unit's own identity"

echo "=== unit_eth: what a kernel OTA hands a slot without eth ==="
eval "$(sed -n '/^# TESTABLE:unit_eth$/,/^}/p' "$TOOL")"
log() { :; }; identity_of() { echo "$GENERIC"; }
ue() { IDENTITY_ETH_RECORD="$T/ue-rec" DEVICE_INFO="$1" EMMC_CID="$T/cid" unit_eth; }
echo $COTT_CID > "$T/cid"; mkinfo "$T/ue-info" Info "smsc95xx.mac_addr=f8:8f:ca:20:39:aa"
echo "f8:8f:ca:00:00:02" > "$T/ue-rec"
check '[ "$(ue "$T/ue-info")" = f8:8f:ca:00:00:02 ]' "the eth record first"
: > "$T/ue-rec"
check '[ "$(ue "$T/ue-info")" = f8:8f:ca:20:39:aa ]' "no record: device_info"
check '[ "$(ue "$T/none")" = "$(derive_eth $COTT_CID)" ]' "no device_info either: derived from the CID"

echo "=== a record from before eth, on a kernel before r34: recorded, nothing staged ==="
slot f88fca051f11 9cac73ca8ff8; echo $COTT_CID > "$T/cid"; echo "$COTTAGE" > "$T/store/identity/radio"
out=$(run personalize --no-boot)
check 'echo "$out" | grep >/dev/null "identity ok: $COTTAGE"' "the old slot holds the radios it should: ok"
check '[ ! -f "$T/state/pending" ]' "no trial for an eth the slot cannot hold"
check '[ "$(cat "$T/store/identity/radio")" = "$COTTAGE" ]' "the radio record is left byte for byte as it was"
check '[ "$(cat "$T/store/identity/eth")" = "$FACTORY_E" ]' "the factory eth goes into identity/eth"
# The record's first line is read verbatim by every nq-kernel-ota since r8
# (fleet review 2026-12-13): one an A/B fallback or an older image brings back
# must still find it equal to the slot, or it stages a trial it can never clear.
if git -C "$HERE" show HEAD:userspace/nexusq-kernel-ota/nq-kernel-ota > "$T/r11" 2>/dev/null \
   && grep >/dev/null '^# TESTABLE:wanted_identity$' "$T/r11"; then
    r11=$( (eval "$(sed -n '/^IDENTITY_GENERIC=/p;/^IDENTITY_OWNER_CID=/p;/^# TESTABLE:derive_identity$/,/^}/p;/^# TESTABLE:wanted_identity$/,/^}/p' "$T/r11")"
            wanted_identity "$(head -n1 "$T/store/identity/radio")" "$COTTAGE" $COTT_CID) )
    check '[ "$r11" = "$COTTAGE" ]' "the committed (r11) wanted_identity reads this record as the slot it is on: no trial"
fi

echo "=== an r34 release flashed onto another unit: its own eth from device_info ==="
COTT_INFO_E=f8:8f:ca:20:39:aa
mkinfo "$T/info" Info "smsc95xx.mac_addr=$COTT_INFO_E"
slot $GEN_W $GEN_B f88fca203e97; echo $COTT_CID > "$T/cid"
out=$(run personalize --no-boot); rc=$?
check '[ $rc -eq 0 ] && echo "$out" | grep >/dev/null "all identity or header id"' "staged; diffcheck counts the eth bytes as identity"
check '[ "$(sh "$TOOL" identity "$T/slotB")" = "$d1 eth=$COTT_INFO_E" ]' "the trial slot carries the radios and the unit's factory eth"
check '[ "$(awk "{print \$5}" "$T/state/pending" | tr , " ")" = "$d1 eth=$COTT_INFO_E" ]' "the pending marker names all three"
nd=$(cmp -l "$T/slotA" "$T/slotB" 2>/dev/null | awk '$1 < 577 || $1 > 608' | wc -l | tr -d ' ')
check '[ "$nd" = 8 ]' "outside the header id 3+3 radio bytes and 2 eth bytes differ (got $nd)"
mkdir -p "$T/dt/ocp/ethernet@1"
dtprop wifi/local-mac-address "$w"; dtprop bt/local-bd-address "$b_rev"
dtprop "ocp/ethernet@1/local-mac-address" f88fca203e97                       # the apk's eth: not the trial
out=$(run autopromote)
check 'echo "$out" | grep >/dev/null "the trial slot did NOT boot"' "radios right but the first unit's eth running: not promoted"
dtprop "ocp/ethernet@1/local-mac-address" "$(echo $COTT_INFO_E | tr -d :)"
out=$(run autopromote)
check '[ ! -f "$T/state/pending" ] && [ "$(sh "$TOOL" identity "$T/slotA")" = "$d1 eth=$COTT_INFO_E" ]' "all three running: promoted"
rm -rf "$T/dt/ocp"

echo
echo "================ $PASS passed, $FAIL failed ================"
[ "$FAIL" -eq 0 ]
