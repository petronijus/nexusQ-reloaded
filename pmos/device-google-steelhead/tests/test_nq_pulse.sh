#!/bin/sh
# nq-pulse.sh, the PulseAudio helpers the service launchers share.
#
# wait_for_pulse: roon-nexusq and librespot-nexusq must not touch PulseAudio
# before it answers. pulseaudio.service is Type=simple here (no sd_notify), so
# After= only orders against the fork, and at boot Roon's load-module calls met
# "Connection refused" and failed the unit (until device r114).
#
# pulse_volume_percent: librespot-nexusq passes it as --initial-volume. Without
# it librespot 0.8.0 sets its mixer -- since r117 the Q's one volume -- to 50 %
# at every start. `pactl` and `nexusq-volume` are stubs on PATH.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
. "$HERE/../nq-pulse.sh"
PASS=0; FAIL=0
check() { if [ "$1" = "$2" ]; then PASS=$((PASS+1)); echo "  PASS  $3"; else FAIL=$((FAIL+1)); echo "  FAIL  $3 (got '$1', expected '$2')"; fi; }
stub() {  # stub <refusals before it answers>
    echo 0 > "$T/n"
    printf '#!/bin/sh\nn=$(cat %s/n); echo $((n+1)) > %s/n\n[ "$n" -ge %s ] && exit 0\necho "Connection refused" >&2; exit 1\n' "$T" "$T" "$1" > "$T/pactl"
    chmod +x "$T/pactl"
}
volstub() {  # volstub <what `nexusq-volume get` prints> [exit]
    printf '#!/bin/sh\n[ "$1" = get ] || exit 2\nprintf "%%s\\n" "%s"\nexit %s\n' "$1" "${2:-0}" > "$T/nexusq-volume"
    chmod +x "$T/nexusq-volume"
}
sleep() { :; }            # no real waiting in the test
PATH="$T:$PATH"

echo "=== wait_for_pulse ==="
stub 0; wait_for_pulse 60; check $? 0 "PulseAudio already up: returns at once"
check "$(cat "$T/n")" 1 "  after exactly one pactl call"
stub 5; wait_for_pulse 60; check $? 0 "refused 5 times, then up: waits and returns 0"
check "$(cat "$T/n")" 6 "  having asked 6 times"
stub 1000; wait_for_pulse 60; check $? 1 "never answers: gives up after its tries (systemd restarts the unit)"
check "$(cat "$T/n")" 60 "  having asked exactly 60 times"

echo "=== pulse_volume_percent ==="
volstub '25 unmuted'
check "$(pulse_volume_percent)" 25 "the Q's own percent, as nexusq-volume reads it"
volstub '40 muted'
check "$(pulse_volume_percent)" 40 "the mute is not part of it"
volstub '0 unmuted'
check "$(pulse_volume_percent)" 0 "silence is 0, not 'unknown'"
volstub '' 1
pulse_volume_percent >/dev/null; check $? 1 "PulseAudio cannot say: status 1, nothing printed"
volstub 'Connection failure: Connection refused' 1
check "$(pulse_volume_percent)" "" "  and no number made up from an error message"

echo "=== nq-vol: the ring's detents ==="
for c in nexusq-volume pactl; do
    printf '#!/bin/sh\necho "%s $*" >> %s/calls\n' "$c" "$T" > "$T/$c"; chmod +x "$T/$c"
done
for a in up down mute; do sh "$HERE/../nq-vol" "$a"; done
check "$(paste -sd, "$T/calls")" "nexusq-volume step +2,nexusq-volume step -2,pactl set-sink-mute @DEFAULT_SINK@ toggle" \
    "a detent is a step on the Q's scale; mute is PulseAudio's"

echo "=== the launchers use it ==="
for f in roon-nexusq librespot-nexusq shairport-nexusq; do
    grep -q '^\. /usr/lib/nexusq/nq-pulse\.sh$' "$HERE/../$f"; check $? 0 "$f sources nq-pulse.sh"
    grep -q '^wait_for_pulse()' "$HERE/../$f"; check $? 1 "$f has no copy of its own"
done
grep -q -- '--mixer alsa --alsa-mixer-device nexusq_vol --alsa-mixer-control Master' "$HERE/../librespot-nexusq"
check $? 0 "librespot drives the nexusq_vol control"
grep -q -- '--initial-volume "\$VOL"' "$HERE/../librespot-nexusq"
check $? 0 "  starting at the sink's current volume"
grep -q -- '--initial-volume [0-9]' "$HERE/../librespot-nexusq"
check $? 1 "  never at a fixed one"

echo
echo "================ $PASS passed, $FAIL failed ================"
[ "$FAIL" -eq 0 ]
