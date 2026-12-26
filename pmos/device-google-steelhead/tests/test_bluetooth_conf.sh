#!/bin/sh
# needs: docker  (tools/dev/test-shell.sh runs it in the docker lane, `just test-sh-docker`)
# The package trigger's two Bluetooth settings (r144), on the files Alpine ships:
#   - default.pa loads the BlueZ module with avrcp_absolute_volume=0, and
#     PulseAudio takes the argument;
#   - main.conf's reconnect list has no Audio Sink (0000110b): the Q never calls
#     a device back to play INTO it.
# Both survive a second run unchanged, and a list someone set is kept.
#
#   sh pmos/device-google-steelhead/tests/test_bluetooth_conf.sh
set -eu
HERE="$(cd "$(dirname "$0")/.." && pwd)"
if [ "${NQS_IN_CONTAINER:-0}" != 1 ]; then
	exec docker run --rm -e NQS_IN_CONTAINER=1 -v "$HERE:/src:ro" \
		"${NQS_IMAGE:-alpine:edge}" sh /src/tests/test_bluetooth_conf.sh
fi

apk add -q pulseaudio pulseaudio-utils pulseaudio-bluez bluez dbus >/dev/null
fail=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: got '$2', want '$3'"; fail=1; fi; }
count() { grep -c "$1" "$2" || true; }
trigger() { sh /src/device-google-steelhead.trigger /etc/pulse /etc/bluetooth >/dev/null; }

pa=/etc/pulse/default.pa
bt=/etc/bluetooth/main.conf
check "control: Alpine loads the module bare" "$(count '^load-module module-bluetooth-discover$' $pa)" 1
check "control: Alpine sets no reconnect list" "$(count '^ReconnectUUIDs' $bt)" 0

trigger
cp $pa /tmp/pa.once; cp $bt /tmp/bt.once
trigger
check "a second run changes nothing" "$(cmp $pa /tmp/pa.once && cmp $bt /tmp/bt.once && echo same)" same
check "the module gets its argument" "$(count '^load-module module-bluetooth-discover avrcp_absolute_volume=0$' $pa)" 1
check "one reconnect list" "$(count '^ReconnectUUIDs=' $bt)" 1
check "it is in [Policy]" "$(sed -n '/^\[Policy\]/,/^\[/p' $bt | grep -c '^ReconnectUUIDs=')" 1
check "the phone's Audio Source is in it" "$(grep '^ReconnectUUIDs=' $bt | grep -c 0000110a)" 1
check "no Audio Sink in it" "$(grep '^ReconnectUUIDs=' $bt | grep -c 0000110b || true)" 0

sed -i 's/^ReconnectUUIDs=.*/ReconnectUUIDs=mine/' $bt
trigger
check "a list someone set is kept" "$(grep '^ReconnectUUIDs' $bt)" "ReconnectUUIDs=mine"

# the module needs a system bus to load; no bluetoothd has to answer on it
mkdir -p /run/dbus; dbus-daemon --system --fork >/dev/null
adduser -D -u 10000 t >/dev/null 2>&1 || true
got=$(su t -s /bin/sh -c '
	export XDG_RUNTIME_DIR=/tmp/xdg; mkdir -p $XDG_RUNTIME_DIR
	pulseaudio -D -n --exit-idle-time=-1 --log-target=file:/tmp/pa.log \
		-L module-native-protocol-unix \
		-L "module-bluetooth-discover avrcp_absolute_volume=0" >/dev/null 2>&1 || true
	for i in $(seq 50); do pactl info >/dev/null 2>&1 && break; sleep 0.1; done
	pactl list short modules | grep -c "module-bluez5-discover.*avrcp_absolute_volume=0"
	pulseaudio -k' || true)
check "PulseAudio hands it on to the BlueZ module" "$got" 1
[ $fail = 0 ] || cat /tmp/pa.log 2>/dev/null || true
exit $fail
