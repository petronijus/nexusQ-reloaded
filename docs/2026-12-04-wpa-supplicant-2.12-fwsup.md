# 2026-12-04 — wpa_supplicant 2.12 hands the handshake to a firmware that cannot do it

## What happened

On 2026-12-02 at 17:47 the Prague Q ran a System update with device r136 and
`nexusq-control` r76 (the udevadm fix,
`docs/2026-12-02-udevadm-lost-in-the-bin-merge.md`). The job installed 291
packages, ended `done` with no trigger errors and rebooted at 18:00, as it
should after a systemd upgrade. The Q did not come back on the network.

Over the USB gadget (172.16.43.1) on 2026-12-04:

- `udevadm` 263 was in place, `systemctl is-system-running` said `running`, no
  failed units, `nq-apk-restore --check` returned 0;
- boots at 18:00, 18:23, 18:50 and 19:14 on 2026-12-02: the Wi-Fi watchdog
  restarting the unit because the link never came up;
- `wlan0` found the AP (`fc:34:97:6f:8b:24`, 5180 MHz, -50 dBm) and every
  connect failed: brcmfmac reported the connect with status 16 (authentication
  timeout), which wpa_supplicant logs as `Authentication with
  fc:34:97:6f:8b:24 timed out` and `CTRL-EVENT-DISCONNECTED reason=3
  locally_generated=1` -- 52 times in the first hour of the boot.

The update had moved `wpa_supplicant` 2.11-r4 → 2.12.1-r0. At debug level the
attempt reads:

```
WPA: Set PMK based on external data - hexdump(len=32): [REMOVED]
nl80211: Key management set PSK
nl80211: Connect (ifindex=14)
nl80211: Connect event (status=16 ...)
wlan0: Event ASSOC_REJECT (12) received
```

`iw phy` lists `4WAY_HANDSHAKE_STA_PSK` and `4WAY_HANDSHAKE_STA_1X`: brcmfmac
advertises them when the firmware reports its in-firmware supplicant
(BRCMF_FEAT_FWSUP, probed through `sup_wpa`). With that flag wpa_supplicant
passes the PSK to the driver and the firmware runs the 4-way handshake. The
selection is the same code in hostap 2.11 and 2.12.1 (`wpas_start_assoc_cb`,
present since 2.7), so the units ran the firmware handshake for months. The
`nl80211: Key management set PSK` line is from the QCA vendor branch and is
printed under 2.11 too; it proves nothing here. What in the 2026-12-02 update
(wpa_supplicant's nl80211 connect changes, NetworkManager 1.58, or something
else) made the BCM4330 firmware (5.90.125, 2012-02-14) stop completing it is
not known.

## The fix (device r137)

`brcmfmac-no-p2p.conf` already set `feature_disable=16` (P2P). It now sets
`feature_disable=8208`: BIT(4) P2P and BIT(13) FWSUP (index in
`BRCMF_FEAT_LIST`, `brcmfmac/feature.h`, 6.18.48). One value only: a second
`options brcmfmac feature_disable=` line would replace the first. The file
keeps its name so that the upgrade replaces it in place.

Without FWSUP brcmfmac does not advertise the offload, and wpa_supplicant runs
the handshake on the host. That is what stock did: the stock kernel's bcmdhd
(`reverse-eng/vmlinux.bin`) carries `wpa_auth`, `wsec_key` and EAPOL strings
and no `sup_wpa` at all, so it never enabled the firmware supplicant. On our
units it is a new path: until r137 the firmware also ran every group-key
rekey, which the host now does.

`/etc` is protected: a unit whose copy of the file was edited by hand would
get r137's as `brcmfmac-no-p2p.conf.apk-new` and keep the old value. The
post-upgrade takes the `.apk-new` (as for the r113 resize-rootfs link). The
Prague Q's copy matched r136 byte for byte.

Live check on the Prague Q: `modprobe -r brcmfmac_wcc brcmfmac; modprobe
brcmfmac feature_disable=8208` → `4WAY_HANDSHAKE` gone from `iw phy`, `wlan0`
connected to `Svatovitske-Internety-5g` with 192.168.20.246 within 25 s.

Test: `pmos/device-google-steelhead/tests/test_brcmfmac_options.py` (exactly
one `feature_disable` value, with the P2P and FWSUP bits); red on the r136
file.

## What it means for the fleet

`wpa_supplicant` comes from Alpine edge, not from our OTA repo, so every unit
takes 2.12 on its next System update whatever we publish, and loses Wi-Fi
after the reboot. Device r137 must be in the OTA repo before any unit's next
System update. A unit on Ethernet keeps working.

The same System update did not reproduce the udevadm loss on the real unit:
`udevadm` was never deleted (no `not found` in `/var/log/apk.log`, the
`systemd-udevd` trigger ran `udevadm control --reload` cleanly), so the r136
trigger had nothing to restore. It ran and printed its one summary line.
Why the chroot lost the file and the unit did not is open.

## Found by the diag after r137: Ethernet renamed to enu1 (device r138)

The full diag after the r137 update (capture `nq-captures/20261204-115055/`)
found `smsc95xx 1-1:1.0 enu1: renamed from eth0` in every boot since the
2026-12-02 update; the boot of 2026-12-01 kept `eth0`. `udevadm info`:
`ID_NET_NAME_PATH=enu1`, `ID_NET_LINK_FILE=/usr/lib/systemd/network/99-default.link`
(`NamePolicy=keep kernel database onboard slot path`); systemd 263 gives a
USB NIC on a platform bus (`ID_PATH=platform-4a064c00.usb-usb-0:1:1.0`) a path
name, which 262 did not. The baked profiles name `eth0`, so neither attached.

r138 ships `/usr/lib/systemd/network/10-nexusq-onboard-eth.link`:
`Path=platform-4a064c00.*-usb-0:1:1.0` and `Driver=smsc95xx`, `NamePolicy=`
empty and `Name=eth0`. The glob is there because the EHCI platform device is
`4a064c00.usb` on 6.18 and `4a064c00.ehci` on the 6.12 kernels, and apk never
updates a unit's kernel. It sorts before `99-default.link`, and the first
matching file wins. It sets no MAC policy, as before (a `persistent` MAC would
fight the profiles' `cloned-mac-address=permanent`); the alternative names
are 99-default.link's.

Live check: with the file in place, `udevadm test-builtin net_setup_link`
chose it ("using specified Name=eth0"), and after an `smsc95xx` unbind/bind
udev left the NIC as `eth0` (no `renamed from eth0` line) and NetworkManager
listed `eth0`. A cable was not plugged in, so the profiles attaching is
inferred from the name, not observed.

Also from that diag, not fixed here:
- the watchdog's chip reset unloads brcmfmac while wlan0 is up, which leaves
  five `bus is down` / `wsec_key error (-5)` / `xmit rejected` lines in the
  kernel log; take wlan0 down first (done in r143; on the Prague Q on 2026-12-20,
  one reset each with Wi-Fi associated: those five lines with r142's reset, none
  with r143's, associated again after both);
- wpa_supplicant 2.12.1 logs `bgscan simple: Failed to enable signal strength
  monitoring` after every connect, although `iw phy` lists `CQM_RSSI_LIST`.

## Open

- ~~Soak on the host-handshake path~~ — done 2026-12-04: sampled every 10 min
  for 8 h (48 samples, every one reachable). Since the r138 boot at 12:30,
  7.2 h with 0 disconnects, 7 group rekeys and 0 watchdog repairs. The one
  disconnect counted before that was in the r137 boot (11:47) before the
  reboot.
- Run one watchdog `reset` rung on r138 (it reloads brcmfmac, which must
  pick up `feature_disable=8208` from modprobe.d again).
- Prague Q: install r137 through a real System update, reboot, check that
  `4WAY_HANDSHAKE` is gone from `iw phy` (the parameter is not in sysfs), and
  run the full diag.
- What in the 2026-12-02 update broke the firmware handshake.
- An update that brings wpa_supplicant but nothing in `_REBOOT_HINTS` does not
  reboot; brcmfmac keeps the old value until the next boot or a watchdog
  reset. Consider `wpa_supplicant` in `_REBOOT_HINTS` (nexusq-control).
- Find why the udevadm loss reproduced in the chroot (v2.1.1 image) and not on
  the Prague Q (apk-tools 3.0.9 running, upgraded to 3.0.11 in the same
  transaction).
