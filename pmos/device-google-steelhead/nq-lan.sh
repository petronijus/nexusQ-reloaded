# shellcheck shell=sh  # sourced, not run: no shebang
# nq-lan.sh — which interfaces are the Q's home network, sourced by the
# services that advertise themselves on it (librespot-nexusq, the zeroconf
# rebind dispatcher).
#
# The Q has three network interfaces: wlan0, eth0 (the on-board LAN9500A, named
# by 10-nexusq-onboard-eth.link) and usb0 (the USB gadget, 172.16.43.1, a
# point-to-point link to one PC). Phones and players reach it on wlan0 or eth0;
# an address on usb0 is unreachable from them, so it must never be advertised.
# Until device r139 everything assumed wlan0 alone, and a Q on Ethernet with
# the Wi-Fi off vanished from the network (GitHub #11).
NQ_LAN_IFACES="${NQ_LAN_IFACES:-wlan0 eth0}"

# TESTABLE:lan_ipv4s
# lan_ipv4s: the IPv4 address of every LAN interface that is on the home
# network, in NQ_LAN_IFACES order, comma-separated (librespot's
# --zeroconf-interface takes exactly that); empty when none is yet.
# wlan0 counts on its address alone, as it always has. eth0 counts only with
# the default route through it: eth-lan (DHCP) has one, while eth-direct —
# the point-to-point cable to one PC at 10.42.0.2, never-default — must not be
# advertised to the home network any more than the usb0 gadget is.
lan_ipv4s() {
	_lan=""
	for _if in $NQ_LAN_IFACES; do
		_a=$(ip -4 -o addr show "$_if" 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -n 1)
		[ -n "$_a" ] || continue
		if [ "$_if" != wlan0 ] && [ -z "$(ip -4 route show default dev "$_if" 2>/dev/null)" ]; then
			continue
		fi
		_lan="${_lan:+$_lan,}$_a"
	done
	echo "$_lan"
}

# is_lan_iface <name>: true when <name> is one of NQ_LAN_IFACES.
is_lan_iface() {
	for _if in $NQ_LAN_IFACES; do
		[ "$_if" = "$1" ] && return 0
	done
	return 1
}
