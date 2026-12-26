#!/bin/sh
# apk trigger on /usr/share/pulseaudio/alsa-mixer/paths.
#
# This runs at the END of the apk transaction, AFTER any package (i.e.
# pulseaudio) has populated that directory — unlike .post-install, which apk may
# run before a dependency's files are unpacked. During the image build the device
# package's .post-install ran too early: bluez's main.conf was already unpacked
# (patched OK) but pulseaudio's mixer paths were NOT, so the Speaker-unity sed
# silently skipped ([ -f ] guard) and the baked image stacked Master+Speaker to
# +48 dB. A trigger is the correct mechanism for "patch a file another package
# owns once it is present."
#
# Pin the TAS5713 per-channel Speaker at unity ([Element Speaker] volume=zero) so
# PulseAudio drives ONLY the Master control for the sink volume (both were
# volume=merge, which PA stacks: Master 0..+24 dB then Speaker another 0..+24 dB
# -> +48 dB at 100%). With Speaker pinned at 0 dB, Master alone carries 0-100%
# (max +24 dB, comfortable near mid). Pairs with kernel patch 0038 (Master dB
# scale shift). Idempotent; re-applies if pulseaudio is ever upgraded.
for dir in "$@"; do
	conf="$dir/analog-output-speaker.conf"
	[ -f "$conf" ] || continue
	sed -i '/^\[Element Speaker\]$/,/^\[/ s/^volume = merge$/volume = zero/' "$conf"
done

# Also force PA interrupt-based scheduling (tsched=0). Timer-based scheduling was
# the biggest cause of the periodic playback crackle on this OMAP4. default.pa is
# pulseaudio-owned; patch it here (trigger) for the same reason as the mixer path.
for dir in "$@"; do
	dp="$dir/default.pa"
	[ -f "$dp" ] || continue
	sed -i 's/^load-module module-udev-detect$/load-module module-udev-detect tsched=0/' "$dp"
	# A Bluetooth sender's volume is the Q's one volume (r144): nexusq-control
	# keeps the two the same. PulseAudio would apply the sender's level to the
	# Bluetooth input as well, a second volume in series that nothing shows.
	# module-bluetooth-discover hands its arguments to module-bluez5-discover.
	sed -i 's/^load-module module-bluetooth-discover$/load-module module-bluetooth-discover avrcp_absolute_volume=0/' "$dp"
done

# The Q is a loudspeaker: it never plays into someone else's (r144). BlueZ's
# default reconnect list has Audio Sink in it, so after a lost link the Q called
# back a projector that is both source and sink AS ITS SOURCE: the projector
# became the Q's speaker and played its own sound itself (cottage Q,
# 2026-12-26). The default list without 0000110b; a list someone set is kept.
for dir in "$@"; do
	bm="$dir/main.conf"
	[ "${dir##*/}" = bluetooth ] && [ -f "$bm" ] || continue
	grep -q '^ReconnectUUIDs' "$bm" || sed -i '/^\[Policy\]/a ReconnectUUIDs=00001112-0000-1000-8000-00805f9b34fb,0000111f-0000-1000-8000-00805f9b34fb,0000110a-0000-1000-8000-00805f9b34fb' "$bm"
done

# Stop the on-screen keyboard (onboard) autostarting. It SIGSEGVs in its native
# osk module on every boot (systemd-coredump), and an on-screen keyboard has no
# purpose on an appliance with no touchscreen and no attached input device. The
# autostart file lives in an lxqt-tablet subdir, not the plain autostart/ dir our
# XDG_CONFIG_DIRS shadow covers, so a trigger neuters onboard's OWN file — the one
# that is certainly read — rather than relying on XDG merge semantics for that
# subpath. `Hidden=true` means the XDG autostart spec treats the entry as absent.
# Idempotent; re-applies if onboard is ever upgraded.
for dir in "$@"; do
	oa="$dir/onboard-autostart.desktop"
	[ -f "$oa" ] || continue
	grep -q '^Hidden=true' "$oa" || printf '\nHidden=true\n' >> "$oa"
done

# Take a new avahi-daemon.conf with our interface list in it (r143). avahi has no
# drop-in directory, so .post-install writes allow-interfaces into avahi's own
# file; apk then sees it as edited and leaves every later version beside it as
# `.apk-new` (the Prague Q ran avahi 0.9 on an old file from 2026-10-15). The list
# in use is carried over, hand-chosen or ours; the replaced file is kept in the
# state directory, since any other edit in it is not carried over. A file without a list is not ours to merge.
av="${NQ_AVAHI_CONF:-/etc/avahi/avahi-daemon.conf}"
av_old="${NQ_STATE_DIR:-/var/lib/nexusq}/avahi-daemon.conf.old"
if [ -f "$av.apk-new" ] && av_list=$(grep '^allow-interfaces=' "$av" 2>/dev/null); then
	if awk -v list="$av_list" '
		/^allow-interfaces=/ { next }
		{ print }
		/^\[server\]/ && !done { print list; done = 1 }
		END { exit !done }' "$av.apk-new" > "$av.merged" \
		&& mkdir -p "${av_old%/*}" && cp -p "$av" "$av_old" \
		&& chmod 0644 "$av.merged" && mv -f "$av.merged" "$av"; then
		rm -f "$av.apk-new"
		echo "nexusq: took the new $av with our $av_list; the old file is $av_old"
		if [ -d "${NQ_SYSTEMD_RUN:-/run/systemd/system}" ]; then
			systemctl try-restart avahi-daemon.service >/dev/null 2>&1 \
				|| echo "nexusq: could not restart avahi-daemon" >&2
		fi
	else
		rm -f "$av.merged"
		echo "nexusq: could not merge $av.apk-new; avahi keeps its old file" >&2
	fi
fi

# Put back files this transaction deleted that the apk database still lists
# (r136). The upgrade of systemd-udevd 262 -> 263 deletes /usr/bin/udevadm on a
# unit whose /bin is a link to usr/bin: apk removes 262's obsolete bin/udevadm
# entry through the link. Without udevadm the next boot has no udev and no
# network, and the System update reboots by itself after a systemd upgrade.
# nq-apk-restore takes the file from the package this transaction installed
# (still in its cache) and checks it against the package's checksum; it never
# fails the trigger. docs/2026-12-02-udevadm-lost-in-the-bin-merge.md
if [ -x /usr/libexec/nexusq/nq-apk-restore ]; then
	/usr/libexec/nexusq/nq-apk-restore --trigger || true
fi

exit 0
