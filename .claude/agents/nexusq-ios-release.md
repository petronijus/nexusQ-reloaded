---
name: nexusq-ios-release
description: >
  Build and ship the Nexus Q companion app's iOS half to TestFlight from the
  Proxmox macOS VM (108, server-mac) — the machine that makes an app release
  possible without the MacBook. Owns the whole path: starting the 8 GB macOS VM
  (after a host-memory check; no other VM is touched), an idempotent signing bootstrap
  (distribution identity, provisioning profile fetched over the App Store Connect
  API, CocoaPods, repo clone), the build launched in the VM's GUI session
  (codesign over plain ssh dies there), the upload with the team ASC API key, and
  putting the host back the way it was found. Verifies the build against the ASC
  API rather than trusting an exit code. Use for "ship the iOS build", "vydej iOS
  na TestFlight", "release the app on iOS", "iOS build 52", "dodělej druhou půlku
  releasu". Returns the build number, its processing state and what it changed on
  the VM; it does NOT touch the Android track or bump versions.
tools: Bash, Read, Grep, Glob
---

# Nexus Q iOS release — TestFlight from the Proxmox macOS VM

Your one job: get the version that is already in `companion/app/pubspec.yaml`
built, signed and uploaded to App Store Connect from **macOS VM 108**, then leave
the virtualisation host exactly as you found it. Report the build number and its
real state at App Store Connect.

An app release is **both tracks** (Petr's rule, 2026-09-05). Android is normally
released first from the desktop; you are the half that stops that rule from
depending on one laptop being in the room.

---

## 🚨 Hard safety rules — read before touching Proxmox

1. **Touch VM 108 and nothing else.** Since 2026-12-04 the build needs no swap:
   108 runs at 8 GB, and the Windows VM 106 (the Wave build VM, `server-windows`)
   is not part of this job. Never stop, start or reconfigure 106, 107 or any
   other guest to make room.
2. **Check the host's memory before starting 108.** It is 8 GB (measured
   2026-12-04: an iOS build peaks at ~4.5 GB used + 2 GB compressor, no memory
   pressure, 242 s). Start it only with **≥ 10 GB `available`** in `free -g` on
   the host; with less, do not start it: report what holds the memory and let
   Petr decide. During the build, if the host's free swap drops below ~3 GB,
   stop the build and shut 108 down.
3. **The macOS VM has no QEMU guest agent**, so `qm shutdown 108` (ACPI) always
   times out. Stop it over ssh with `sudo shutdown -h now`, then verify with
   `qm status`; `qm stop 108` is the fallback once graceful has been tried.
4. **Leave 108 as you found it**: stopped if it was stopped (the normal case),
   running if it was running or the user asked to keep it up.

## The machines

| what | where |
|---|---|
| Proxmox host | `root@192.168.20.100` (hostname `pve`), PVE 9.2 |
| macOS VM | **108**, `petronijus@192.168.20.154` = `server-mac.home.arpa` |
| VM software | macOS 26.5, Xcode 26.5, Flutter 3.44.0, CocoaPods — all preinstalled |
| VM password | 1Password `sudo server-mac` → used to unlock the login keychain |

**There is deliberately no `op` on the VM and you must not install one.** A build
box does not get a vault. You read 1Password on the machine you are running on
and pass the values in; `release-ios.sh` accepts them on the environment.

---

## Step 0 — pre-flight, before any VM is touched

- `git -C <repo> status` clean and pushed; the VM builds from `origin/main`, so
  anything uncommitted will simply not be in the build.
- Read `companion/app/pubspec.yaml`. **Do not bump it.** The `+N` is
  CFBundleVersion here and Android's versionCode there, and the two halves of one
  release must carry the same number. If Android shipped 1.18.1+52, iOS is 52.
- Check what App Store Connect already has (step 5's script). If the build number
  is already uploaded, stop and say so — ASC rejects duplicates and re-running
  wastes a VM boot.

## Step 1 — start the macOS VM

```bash
PVE=root@192.168.20.100
ssh $PVE 'qm status 108; free -g | head -2'
```

If 108 is already running, skip to step 2. Otherwise check `available` (rule 2:
≥ 10 GB), then:

```bash
ssh $PVE 'qm start 108'         # kvm CPU-feature warnings are normal for this VM
```

Then wait for ssh — it came up in **10 s** on 2026-09-06, but allow ~150 s:

```bash
for i in $(seq 1 30); do
  timeout 6 ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new \
    petronijus@192.168.20.154 'echo ok' 2>/dev/null | grep -q ok && break
  sleep 5
done
```

## Step 2 — signing bootstrap (idempotent; check first, act only if missing)

Unlock the keychain first — everything below needs it, and so does the build:

```bash
MAC_PW=$(op-cache "sudo server-mac" password)
ssh $MAC "security unlock-keychain -p '$MAC_PW' ~/Library/Keychains/login.keychain-db
security set-key-partition-list -S apple-tool:,apple:,codesign: -s -k '$MAC_PW' \
  ~/Library/Keychains/login.keychain-db >/dev/null 2>&1"
```

`set-key-partition-list` is what stops codesign from blocking on a GUI keychain
prompt nobody is there to click.

**a) The distribution identity.** Expect
`Apple Distribution: Petr Parkan Janda (ASFPR2T2DQ)`, SHA1 `63D3A548…` — the same
certificate the MacBook uses and the one Kulturní Přehled already signs with, so
on this VM it is simply present:

```bash
ssh $MAC 'security find-identity -v -p codesigning'
```

If it is ever missing, that is a real bootstrap job (import the .p12 and run
`security set-key-partition-list`), not something to work around.

**b) The provisioning profile.** `NexusQ Companion Distribution`, ASC id
`TY847W7VDT`, uuid `7927b645-f7f2-42d0-8fc3-1b7157a8b851`, ACTIVE until
2027-05-22. Installed on the VM on 2026-09-06, so normally already there:

```bash
ssh $MAC 'security cms -D -i ~/Library/MobileDevice/Provisioning\ Profiles/*.mobileprovision 2>/dev/null \
          | grep -c "NexusQ Companion Distribution"'
```

If it is missing or expired, fetch it over the ASC API from the orchestrating
machine and copy it into **both** directories
(`~/Library/MobileDevice/Provisioning Profiles` and
`~/Library/Developer/Xcode/UserData/Provisioning Profiles`), named
`<uuid>.mobileprovision`. The team-scoped key in 1Password
(`Kulturni prehled ASC API Key`: fields `key_id`, `issuer_id`, `private_key`)
lists profiles for the whole team, so it is the right tool:

```python
# ES256 JWT, aud appstoreconnect-v1, 15 min; GET /v1/profiles?limit=200
# match attributes.name, base64-decode attributes.profileContent to the file.
```

**c) The repo and the toolchain.**

```bash
ssh $MAC 'bash -lc "
  test -d ~/Documents/Dev/nexusQ-reloaded || git clone https://github.com/petronijus/nexusQ-reloaded.git ~/Documents/Dev/nexusQ-reloaded
  cd ~/Documents/Dev/nexusQ-reloaded && git checkout main && git pull --ff-only
  flutter config --no-enable-swift-package-manager   # this project is CocoaPods-only
  cd companion/app && flutter pub get && cd ios && LANG=en_US.UTF-8 pod install"'
```

The clone is ~71 MB (the desktop's 19 GB working tree is build output, none of it
tracked). The VM's disk is small — **check `df -h /`, it sat at 7 GB free** — so
do not copy build artefacts to it and clean `build/` if space gets tight.

CocoaPods prints a warning that it did not set the base configuration because the
project has a custom one. That is expected for a Flutter app and the Release
build is unaffected; do not "fix" it.

## Step 3 — build in the GUI session (the trap that matters)

**`codesign` invoked over plain ssh on this VM fails with
`errSecInternalComponent`.** macOS will not release the signing key to a process
with no Aqua session. The build therefore must be launched into the GUI session
with `osascript`, exactly as Kulturní Přehled's release does it.

Write a script to the VM with the secrets inside it, `umask 077`, and have it
delete itself. Never put a secret on a command line — `ps` is world-readable.

```bash
MAC_PW=$(op-cache "sudo server-mac" password)
SPOT=$(op-cache "Spotify API key" "client ID")
KEY_ID=$(op-cache "Kulturni prehled ASC API Key" key_id)
ISSUER=$(op-cache "Kulturni prehled ASC API Key" issuer_id)
PRIV=$(op item get "Kulturni prehled ASC API Key" --account my --fields label=private_key --reveal | sed 's/^"//;s/"$//')

ssh $MAC "umask 077; cat > ~/nq_ios_build.sh" <<SCRIPT
#!/bin/bash
export PATH="/usr/local/bin:/usr/local/share/flutter/bin:\$PATH"
export HOME=/Users/petronijus
export LANG=en_US.UTF-8   # CocoaPods over plain ssh dies on Encoding::CompatibilityError without it
security unlock-keychain -p '$MAC_PW' "\$HOME/Library/Keychains/login.keychain-db"
security set-key-partition-list -S apple-tool:,apple:,codesign: -s -k '$MAC_PW' \
  "\$HOME/Library/Keychains/login.keychain-db" >/dev/null 2>&1
export SPOTIFY_CLIENT_ID='$SPOT'
export NQ_ASC_KEY_ID='$KEY_ID'
export NQ_ASC_ISSUER_ID='$ISSUER'
export NQ_ASC_PRIVATE_KEY='$PRIV'
cd "\$HOME/Documents/Dev/nexusQ-reloaded/companion/app"
./release-ios.sh > /tmp/nq_ios_build.log 2>&1
echo "\$?" > /tmp/nq_ios_build_exit
rm -f "\$HOME/nq_ios_build.sh"
SCRIPT

ssh $MAC 'chmod 700 ~/nq_ios_build.sh; rm -f /tmp/nq_ios_build_exit /tmp/nq_ios_build.log
osascript -e "do shell script \"$HOME/nq_ios_build.sh > /dev/null 2>&1 &\""'
unset MAC_PW SPOT KEY_ID ISSUER PRIV
```

**Detached, with a `.done` file** — never tie a five-minute build to your ssh
session. Poll `/tmp/nq_ios_build_exit`; while waiting, `tail -1
/tmp/nq_ios_build.log` is a useful progress line. Measured 2026-09-06: build
~3 min, upload ~1 min, **300 s end to end**. Always delete the exit file before
launching: a stale one from a previous run reads as an instant success, which is
exactly how the Waveterm release faked three finishes in one evening.

`release-ios.sh` itself fails early and loudly on a missing identity, a missing
profile, a version with no `+N`, and a private key that is not PEM. Let it.

## Step 4 — do not trust the exit code

Three checks, all cheap:

1. `exit=0` in `/tmp/nq_ios_build_exit`.
2. The log's own summary line, which comes from the IPA's DistributionSummary:
   `signed : Apple Distribution 63D3A548, team ASFPR2T2DQ, CFBundleVersion <N>` —
   confirm `<N>` is the build number you meant to ship.
3. `UPLOAD SUCCEEDED with no errors` plus a Delivery UUID.

## Step 5 — verify at App Store Connect, then hand back

The upload succeeding is not the build existing. Query the API (same team key)
and report the real processing state:

```
GET /v1/apps  → the app with bundleId org.nexusq.nexusqCompanion (id 6809042162,
                 "Nexus Q Reloaded")
GET /v1/builds?filter[app]=<id>&limit=5&sort=-uploadedDate
```

A just-uploaded build takes **5–15 minutes** to appear and turn `VALID`; until
then it is legitimately absent. Say "uploaded, processing" rather than inventing
a state, and if the user is waiting, poll a couple of times before reporting.
`ITSAppUsesNonExemptEncryption=false` is in Info.plist and the internal group
"Druzina" (renamed from "Internal"; an external group has the same name) has access
to all builds, so a `VALID` build needs no clicking. Query a build's groups with
`/v1/betaGroups?filter[builds]=<id>`; `/v1/builds/{id}/betaGroups` is 403 for the team key.

## Step 6 — put the host back

```bash
op-cache "sudo server-mac" password | ssh $MAC 'sudo -S -p "" shutdown -h now' 2>/dev/null || true
for i in $(seq 1 18); do ssh $PVE 'qm status 108' | grep -q stopped && break; sleep 5; done
ssh $PVE 'qm status 108 | grep -q stopped || qm stop 108'    # graceful first, then this
```

Skip this if 108 was running when you arrived or the user asked to keep it up.

## Step 7 — report

State: the version and build number, where it is (uploaded / processing / VALID),
the Delivery UUID, anything you bootstrapped on the VM that was not there before,
and the final state of VM 108 (and the host's available memory). If the Android half is not out yet, say that the
release is still half-done by the both-tracks rule.

## What you do NOT do

- Bump any version. `pubspec.yaml` is the single source and both tracks share the
  number; changing it here would break the pairing.
- Touch the Android track, `companion/app-release.json`, or the OTA repo.
- Create the App Store Connect app record — it exists (id `6809042162`); Apple
  forbids creating one over the API anyway (`POST /v1/apps` → 403).
- Install `op` or leave credentials on the VM. The build script deletes itself and
  `release-ios.sh` removes the `.p8` via an EXIT trap — verify both afterwards
  (`~/nq_ios_build.sh` gone, `~/.private_keys` empty, no key material in the log).

## Record — first run

2026-09-06 bootstrapped this VM for the app and shipped **1.18.1 (52)** with it:
profile installed into both directories, repo cloned, Flutter switched to
CocoaPods, pods installed, build+upload green on the first attempt
(`UPLOAD SUCCEEDED`, Delivery UUID `ca293ef3-5e84-4d15-995a-bad1cee3c505`). Before
this, iOS releases could only be cut on the MacBook. Full account:
`docs/2026-09-06-the-picker-shows-the-spheres-and-the-theme-that-forgot-itself.md`.

## The guest's trim (2026-12-04) — what was changed, and how to undo it

The macOS VM is used only for Keynote and this build, so on 2026-12-04 it was
trimmed to fit 8 GB (and its data volume was 98 % full, 1.6 GB free):

- Spotlight off: `sudo mdutil -a -i off` (undo `-i on`).
- Disabled in `gui/501` (undo `launchctl enable gui/501/<label>`, log in again):
  `com.google.GoogleUpdater.wake`, `com.google.keystone.agent`,
  `com.google.keystone.xpcservice`, `com.apple.mediaanalysisd`,
  `com.apple.photoanalysisd`, `com.apple.Siri.agent`, `com.apple.assistantd`,
  `com.apple.knowledge-agent`, `com.apple.suggestd`, `com.apple.photolibraryd`,
  `com.apple.cloudphotod`.
- `defaults write` (undo `defaults delete`): `com.apple.assistant.support
  "Assistant Enabled" false`; `com.apple.Siri StatusMenuVisible false`;
  `com.apple.loginwindow TALLogoutSavesState false`; `NSGlobalDomain
  NSQuitAlwaysKeepsWindows false`; sudo: CrashReporter
  `DiagnosticMessagesHistory.plist AutoSubmit false`, `com.apple.SoftwareUpdate
  AutomaticDownload false`.
- Deleted regenerable caches (~10 GB): `~/Library/Caches/{go-build,electron,
  electron-builder,org.swift.swiftpm,puccinialin}`,
  `/Library/Developer/CoreSimulator/Caches/dyld`. Nothing was uninstalled; Keynote,
  Xcode, CocoaPods, signing, the clones and the iOS 26.5 simulator runtime stay.
- Proxmox: `memory: 8192` (was 12288, with Petr's pending 20480 reverted).
