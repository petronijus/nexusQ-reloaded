#!/bin/sh
# nq-lan.sh and the zeroconf rebind dispatcher on a Q that is on Wi-Fi, on
# Ethernet, or on both (GitHub #11: with the Wi-Fi off, a Q on Ethernet vanished,
# because librespot only ever advertised the wlan0 address).
#
# `ip`, `pgrep`, `systemctl` and `logger` are stubs on PATH; the dispatcher reads
# librespot's command line from a fake /proc (NQ_PROC).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
check() { if [ "$1" = "$2" ]; then PASS=$((PASS+1)); echo "  PASS  $3"; else FAIL=$((FAIL+1)); echo "  FAIL  $3 (got '$1', expected '$2')"; fi; }

# addrs <wlan0 address or -> <eth0 address or -> <usb0 address or -> [eth0 default route: yes|no]
# eth0 carries the default route unless told otherwise: eth-lan (DHCP) does,
# eth-direct (the point-to-point PC cable, never-default) does not.
addrs() {
	_er=$( [ "${4:-yes}" = yes ] && echo "default via 192.168.1.1 dev eth0" )
	cat > "$T/ip" <<EOF
#!/bin/sh
case "\$*" in
	*"route show default dev eth0"*) [ "$2" = - ] || echo "$_er" ;;
	*"route show default dev"*) ;;
	*"show wlan0"*) [ "$1" = - ] || echo "3: wlan0    inet $1/24 brd x scope global wlan0" ;;
	*"show eth0"*)  [ "$2" = - ] || echo "2: eth0    inet $2/24 brd x scope global eth0" ;;
	*"show usb0"*)  [ "$3" = - ] || echo "4: usb0    inet $3/24 brd x scope global usb0" ;;
esac
EOF
	chmod +x "$T/ip"
}
PATH="$T:$PATH"
. "$HERE/../nq-lan.sh"

echo "=== lan_ipv4s ==="
addrs 192.168.20.246 - 172.16.43.1
check "$(lan_ipv4s)" 192.168.20.246 "Wi-Fi only: the wlan0 address, never the usb0 gadget's"
addrs - 192.168.1.50 172.16.43.1
check "$(lan_ipv4s)" 192.168.1.50 "Ethernet only (Wi-Fi off): the eth0 address"
addrs 192.168.20.246 192.168.1.50 172.16.43.1
check "$(lan_ipv4s)" 192.168.20.246,192.168.1.50 "both: comma-separated, wlan0 first"
addrs - - 172.16.43.1
check "$(lan_ipv4s)" "" "no LAN address yet: empty, even with the gadget up"
addrs 192.168.20.246 10.42.0.2 172.16.43.1 no
check "$(lan_ipv4s)" 192.168.20.246 "eth-direct (a PC cable, no default route) is not the home LAN"
addrs - 10.42.0.2 172.16.43.1 no
check "$(lan_ipv4s)" "" "eth-direct alone: nothing to advertise"

echo "=== is_lan_iface ==="
is_lan_iface wlan0; check $? 0 "wlan0 is LAN"
is_lan_iface eth0;  check $? 0 "eth0 is LAN"
is_lan_iface usb0;  check $? 1 "usb0 (the gadget) is not"

echo "=== 85-nexusq-zeroconf-rebind ==="
# librespot running as pid 42, pinned to <pin>
pinned() {
	mkdir -p "$T/proc/42"
	printf '/usr/bin/librespot\0--zeroconf-interface\0%s\0--cache\0/x\0' "$1" > "$T/proc/42/cmdline"
}
printf '#!/bin/sh\necho 42\n' > "$T/pgrep"
printf '#!/bin/sh\necho "$*" >> %s/restarts\n' "$T" > "$T/systemctl"
printf '#!/bin/sh\n:\n' > "$T/logger"
chmod +x "$T/pgrep" "$T/systemctl" "$T/logger"
rebind() { rm -f "$T/restarts"; NQ_PROC="$T/proc" NQ_LAN_SH="$HERE/../nq-lan.sh" sh "$HERE/../85-nexusq-zeroconf-rebind" "$1" "$2"; [ -f "$T/restarts" ] && echo restarted || echo kept; }

addrs 192.168.20.246 - 172.16.43.1; pinned 192.168.20.246
check "$(rebind wlan0 dhcp4-change)" kept "a DHCP renewal on the same address: no restart"
addrs 192.168.20.246 192.168.1.50 172.16.43.1; pinned 192.168.20.246
check "$(rebind eth0 up)" restarted "a cable plugged in: eth0's address joins, librespot is re-pinned"
addrs 192.168.20.246 - 172.16.43.1; pinned 192.168.20.246,192.168.1.50
check "$(rebind eth0 down)" restarted "the cable pulled: the dead eth0 address is dropped"
addrs - 192.168.1.50 172.16.43.1; pinned 192.168.1.50
check "$(rebind usb0 up)" kept "the USB gadget coming up is none of its business"
addrs - - 172.16.43.1; pinned 192.168.1.50
check "$(rebind eth0 down)" kept "no LAN address left: the wrapper's own wait covers it"

echo
echo "================ $PASS passed, $FAIL failed ================"
[ "$FAIL" -eq 0 ]
