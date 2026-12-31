# companion/ — modern Nexus Q companion app

A new, modern companion app for the **postmarketOS / `nexusqd`** Nexus Q. The original Google
"Nexus Q" Android app (`com.google.android.setupwarlock`) is dead — its entire setup/control flow
depended on Google's Android@Home cloud, which was decommissioned in 2013, so it can no longer even
finish pairing a device.

This app replaces it for a Q we now fully control on the local network.

## Status

Shipped and in daily use on Android and iOS. The app is versioned on its own
track: the version is in [`app/pubspec.yaml`](app/pubspec.yaml), what the
GitHub-release APK offers itself in [`app-release.json`](app-release.json), and
the history in [`../CHANGELOG.md`](../CHANGELOG.md). The original app was
reverse-engineered first; the feature catalog, the three local wire protocols
(discovery / pairing / control RPC) and the keep/modernize/drop/add triage are in
[`../docs/2026-06-30-companion-app-RE.md`](../docs/2026-06-30-companion-app-RE.md).

## What it does

The app talks to `nexusq-control`
([`../userspace/nexusq-control/`](../userspace/nexusq-control/README.md)) over
[`PROTOCOL.md`](PROTOCOL.md): line-delimited JSON on TCP 45015, found by mDNS
(`_nexusq._tcp`).

- **Find and set up.** Discovery with a picker when there are several Qs; a setup
  wizard that puts an unconfigured Q on Wi-Fi over Bluetooth (§8, Android only);
  NFC tap-to-connect (§7).
- **Sound.** Volume and mute of the active output, speaker / optical / HDMI
  output selection, and a seven-band hardware equalizer (§14).
- **Lights.** LED ring on/off and its schedule, brightness with ambient dimming,
  colour theme, music visualisation.
- **Now playing.** Metadata and Spotify's "up next"; play / pause / skip for
  Spotify (through the Web API, with a linked account), AirPlay and Roon.
- **Bluetooth devices.** Pairing in both directions (§9); the Q has no screen or
  input device, so the app is its Bluetooth settings panel.
- **Device settings.** Name, streaming services on/off with their logs, Wi-Fi and
  Bluetooth switches, HDMI desktop.
- **Health.** A live panel fed over MQTT by `nexusq-mqtt`; saving the broker
  login also provisions it to the Q (§13).
- **Updates.** "What's new" alerts for a release, and device App and System
  updates with their progress (§12). The `github` flavor of the Android app also
  updates itself.

Not implemented: fixed-volume line-out, A/V sync delay, and a client `hello` /
auth handshake (PROTOCOL §5). That handshake is client authentication, not the
Bluetooth pairing of §9.

Decompiled originals (non-redistributable Google code) are kept out of this public repo, under
`private/nexusq-original/companion/` (gitignored).

## What v1 ships

The control surface distilled from the RE: **master volume/mute**, **LED color theme
(breathing hue) + brightness**, the **music visualisation** (5 scenes), **now-playing**, and
device/state readback — over the v1 protocol ([`PROTOCOL.md`](PROTOCOL.md), line-delimited
JSON on TCP 45015, mDNS `_nexusq._tcp`), bridged to `nexusqd` + ALSA softvol +
`librespot --onevent` by `nexusq-control`.

**Transport (play/pause/next) is `unavailable` in v1** (librespot has no local transport API —
control happens from the Spotify app). Still deferred to a future protocol revision
(PROTOCOL.md §5): fixed-volume line-out, A/V sync delay, and the **client↔bridge
`hello`/auth handshake + token** (that is *client authentication* — **not** the
**Bluetooth** pairing of §9, which shipped in v1.10.0). _(**Output routing**
— speaker/optical/HDMI — is no longer deferred: it shipped in **v1.6.15** as
`listOutputs`/`setOutput`.)_
