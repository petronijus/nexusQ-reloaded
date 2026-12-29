# 2026-12-02 — udevadm lost in the bin-merge, and the System update that would have rebooted into it

## What happens

At 00:07 on 2026-12-02, pmaports edge moved systemd to **263_rc1** (commits
`48c5e3bc` "upgrade to 263_rc1" and `ddd6aef7` "cleanups for udevd
subpackage"). The package comes from
`mirror.postmarketos.org/postmarketos/extra-repos/systemd/main`, not from our
OTA repo, so a unit takes it on its next System update whatever we publish.

`systemd-udevd` 262 recorded `udevadm` twice in the apk database:
`bin/udevadm` (a symlink in the package) and `usr/bin/udevadm`. 263 ships only
`usr/bin/udevadm`. On a unit, `/bin` is a symlink to `usr/bin`. During the
upgrade, apk first installs the new `usr/bin/udevadm` and then removes the
obsolete `bin/udevadm`. That removal follows `/bin -> usr/bin` and unlinks the
file it has just installed.

After the transaction:

- `/usr/bin/udevadm` is gone; `/usr/lib/systemd/systemd-udevd -> ../../bin/udevadm`
  and `/usr/bin/udevd` dangle;
- the `systemd-udevd` trigger and `device-mapper-udev`'s post-upgrade print
  `udevadm: not found`;
- `postmarketos-mkinitfs`'s trigger fails on `unable to add "/bin/udevadm"`;
- apk ends with `1 error` and exits 1. `_apk_failed` treats that as committed,
  because a failed mkinitfs trigger is in `_INERT_TRIGGERS`.

systemd changed, so `rebootRecommended` is true and `OtaRunner._apply` reboots.
The next boot has no udev: no module autoload, no firmware requests and no
network. Recovery is a serial console or a reflash. The cottage Q is a car
journey away.

The layout split (`/usr/sbin` real or merged) does not matter. An already
merged root loses `udevadm` the same way (control run `05-merged-control.log`
in `nq-captures/2026-12-02-split-layout-ota-test/`). Every unit on
`systemd-udevd` 262 with `bin/udevadm` in its database is exposed. The Prague Q
is one of them: `systemd-udevd-262.2-r0`, and `apk upgrade --simulate` offers
263_rc1.

`apk fix systemd-udevd` restores the file. A second `apk fix` re-runs mkinitfs
cleanly. Neither can run inside the transaction (apk holds its lock), and the
runner reboots before anyone could run it.

## The fix

**device r136, `nq-apk-restore`.** The device trigger now also watches
`/usr/bin:/usr/sbin:/bin:/sbin:/lib:/usr/lib:/usr/lib/systemd` (apk matches
the exact directory that changed, not its subdirectories) and runs
`/usr/libexec/nexusq/nq-apk-restore --trigger`. It reads the apk database,
lists files under the merged directories that are not on disk, and restores
them from the cached `.apk` of the package. The System update installs from
`/var/cache/nexusq-ota`, so the package is always there. apk's own caches are
searched too.

- **Which version.** When triggers run, apk has not rewritten its database
  yet. Seen in the chroot: the trigger listed 354 "missing" files, nearly all
  of them files the upgrade had removed on purpose. So `V:` cannot be trusted
  there. The version is the cached package whose other files on disk all match
  their checksums.
- **When versions disagree.** If two cached versions both look like the one on
  disk and disagree on the file, nothing is restored.
- **Integrity.** A member is placed only when its content matches the SHA1
  that apk stores in the package (`APK-TOOLS.checksum.SHA1`). The file is
  written to a temporary name and renamed into place, and never over an
  existing path.
- **Quiet in the trigger.** Inside the transaction, unrestored entries are
  summarised in one line, because the database is stale. `--check` after apk
  exits is the verdict.
- **Never fails the trigger.** A failing trigger would only flag
  device-google-steelhead.
- **Only real paths.** An entry under an alias (`bin/udevadm` through
  `/bin -> usr/bin`) is never written: a stale alias symlink placed through
  the link would block the real file.
- **How the file is written.** The owner is resolved by name in the target's
  `/etc/passwd` and `/etc/group`, as apk does; the builder's numbers can
  differ, for example for `messagebus`. Binary xattrs such as
  `security.capability` are written back byte for byte. The file goes to a
  temporary name, is renamed into place, and the directory is fsynced, so
  the restore survives a power cut before the reboot. A failure never leaves
  the temporary file behind, and never stops the other files.
- **Trigger order.** In the chroot run, `systemd-udevd`'s own trigger
  (`udevadm control --reload`) and mkinitfs ran before the device trigger,
  so they still saw no `udevadm`. mkinitfs stays flagged. On the Q that is
  harmless: it boots the flashed boot partition, and `_INERT_TRIGGERS`
  already tolerates it.

**nexusq-control r76, `OtaRunner._repair_missing`.** r75 was built once
from a first draft, which a fleet-safety review sent back, and never
published. The runner:

1. Runs `nq-apk-restore --check` before the job, as the baseline of what was
   already missing.
2. Runs it again after the install, and on the zero-change path too.
3. Treats as its own a file missing now that was not missing at the start,
   plus anything an earlier job left missing (`ota-missing.json` beside the
   job file).
4. Restores those from the job's cache, before the purge.
5. Runs `apk fix` on the owning packages through `_run_apk`, which never
   kills apk on a timeout.
6. If one is still missing, fails the job with `files are missing after the
   update (...); not rebooting -- run apk fix ...` and records it as owed.

A failed job does not reboot. A retry with nothing to install still fails
while the file is owed. A gap that was there before and is not ours, such as
a file of a package edge no longer carries, is logged and never fails a job.
`--check` says "missing" with exit 3, because a Python crash exits 1. Any
other status, a timeout or a failure to start fails the job without a reboot
rather than reading as "nothing missing". If the tool is absent (device
before r136), the check is skipped.

The runner check covers jobs run by r76 and later. The jump to systemd 263
itself is run by whatever runner the unit has (r74 today), whose process
predates the transaction. For that jump, the device trigger is the protection.
Device r136 must therefore be in the OTA repo before, or together with, any
unit's next System update.

## How it was tested

- Chroot: an armv7 chroot of `nexusq-rootfs-v2.1.1` grown to 6 GiB, with the
  exact OtaRunner sequence (`run-ota.sh`: update, plan, install with
  `--cache-predownload`, `upgrade --available --ignore linux-google-steelhead`)
  against edge on 2026-12-02. Captures are in
  `nq-captures/2026-12-02-udevadm-restore-test/`.
  - **A (no fix):** `/usr/bin/udevadm` missing, `udevadm --version` fails, 1
    missing file. This is the failure, seen.
  - **B (fix in a package installed beforehand):** the trigger restored
    `/usr/bin/udevadm` (263) from
    `/var/cache/nexusq-ota/systemd-udevd-263_rc1-r0.e0634afe.apk`.
    `udevadm --version` printed `263`. 0 files missing.
  - **C/D (the real shape):** a test package at r0 (trigger only on
    `/etc/pulse`, no tool, like device r135) upgraded to r1 (the r136 trigger
    and tool) in the same transaction as systemd 263. apk ran the r1 trigger,
    which restored `udevadm`. 0 files missing.
- Host tests: `pmos/device-google-steelhead/tests/test_apk_restore.py`
  (restore, version chosen by disk, other versions never used, cached versions
  that disagree, checksum, prefix names, symlinks, no overwrite, never through
  an alias, binary xattrs, owner by name, no temp file left, trigger mode,
  scope, exit codes) and `userspace/nexusq-control/tests/test_ota_jobs.py`
  (restore before purge and before reboot, `apk fix` fallback through
  `_run_apk`, still-missing fails without reboot, owed files on a retry with
  nothing to install, pre-existing gaps never fail a job, a crashed, unstartable
  or pre-install check never reboots). Each guard was reverted and seen red.
- Prague Q, read-only: `nq-apk-restore --check` returned 0 (nothing missing)
  in 5.5 s at `nice 19`. The first version scanned the whole database and
  took 23 s; four fifths of the entries are under `usr/share`, which no alias
  reaches.

- Prague Q, System update on 2026-12-02 (291 packages, job `done`): `udevadm`
  was not deleted on the real unit, so the trigger had nothing to restore; it
  ran and printed its summary line. The unit then stayed offline for another
  reason, wpa_supplicant 2.12: `docs/2026-12-04-wpa-supplicant-2.12-fwsup.md`.

## 2026-12-28: the trigger looks only where a link can mislead apk (device r147)

The first large System update with the tool, on the cottage Q on 2026-12-23
(r142, 443 packages), timed it: about 7 minutes of CPU at the end of the
transaction, all of it before apk wrote its database. 104 upgraded packages had
dropped 352 files that the stale database still listed, and the tool unpacked
every cached version of each one, 494 MiB, to find that the new version does
not ship the file. It restored nothing. The job reported `stalled` meanwhile.
The run the evening before, under the old bridge's 600 s limit, ended in this
same trigger with the database unwritten.

None of that needs a package. apk removes an obsolete entry by the path the
**old** version listed. A path that leads through a directory link can be the
file the new version has just installed: `bin/udevadm` is `usr/bin/udevadm`.
`usr/lib/libfoo.so.1` is simply gone. So `--trigger` now keeps only the missing files that the
stale database lists under a linked directory (`lost_through_links`), under
their real path, and opens the packages of those alone. Without `--trigger`
nothing changes: the database is current then, and every missing file counts.

- Between the two units' recorded states (Prague 2026-11-22, cottage
  2026-12-23), 104 upgraded packages have missing files; through links it is
  one, the kernel package, which the System update ignores.
- On the cottage Q, with the Prague database of 2026-11-22 bind-mounted over
  its own in a private mount namespace and no package cache: 529 missing files
  in 126 packages (upgraded or no longer installed), 155 of them through
  links, all in the kernel package;
  **5.4 s** at `nice 19`. Opening packages is not in that number, because none
  was available; in a real update it is only what those files' packages take.
- A file that **moved** out of an alias (the old version lists only
  `bin/udevadm`, the new one ships `usr/bin/udevadm`) is lost the same way. The
  trigger missed it before, since the new package has no `bin/udevadm`; the
  update job's own check caught it. The trigger now restores it as well.
  systemd is such a package: the Prague database lists `init`, `reboot` and
  `shutdown` only under `sbin/` and `usr/sbin/`, the cottage's under `usr/bin/`.
- The reverse, a file that moves from `usr/bin/` to a linked `usr/sbin/` (a
  systemd downgrade), is lost too. No version of the trigger restores it,
  because nothing is written through a link. `--check` lists it and `apk fix`
  reinstalls it; the update job does both, a hand-run `apk upgrade` does not.
  The trigger still ends with its one line that points at `--check`.
- What the trigger no longer does: restore a file that was already missing
  before the transaction. `nq-apk-restore` by hand does. The update job logs
  such a file, unless an earlier job lost it (next section).

## 2026-12-28: a job that ends early remembers what it lost (nexusq-control r86)

`OtaRunner.run` left before `_repair_missing` in two places: when a shutdown
came during the install, and when `_apk_failed` gave a reason although apk had
committed (a failed trigger). A power cut or a crash of the runner skips it too.
Nothing was recorded, so the next job found the file gone at its start, took it
for an old gap, logged it and could reboot. Found by a review of r147, not seen
on a unit.

- **The baseline is written before the install.** `ota-missing.json` gets
  `"unverified": {"kind", "before"}` before apk changes a file, and
  `_repair_missing` removes it when it has a verdict. A job that finds the
  record open judges by its `before` instead of by what is missing now. That
  covers every way to end early. If the record cannot be written, the install
  does not start.
- **An early end repairs at once.** After a shutdown during the install, or a
  committed transaction with an error, the runner still checks, restores and, if
  needed, runs `apk fix`, because the next boot needs the file whoever starts
  it.
- **A shutdown leaves time for it.** The cottage's install on 2026-12-23 took
  19.5 min and the unit's `TimeoutStopSec` was 20 min, after which systemd kills
  apk. It is 25 min now, under the 30 min of `reboot.target`, and no `apk fix`
  starts later than 15 min after the shutdown was asked for; the record then
  stays open for the next job.
- **Only after a commit.** apk renames a new database over the old one at the
  end, so the runner compares the file's inode, time and size, and wants apk's
  summary line (`... in N packages`) as well: another apk can commit while ours
  fails on the lock, for example `nq-kernel-ota` at boot. Without a commit
  the database describes the old packages and everything they dropped looks
  lost; the record then stays open for the next job. Checked with apk 3.0.11 in
  an Alpine container: the file changes after an install, and after one whose
  trigger failed; it does not after `--simulate`, an unknown package, a failed
  download, or apk killed inside a trigger with the new files already on disk.
  A locked database ends without a summary.
- **A daemons job leaves an open System record alone.** It upgrades only our
  daemons, so after an interrupted System update the rest of the database is
  still old. It never reboots. The next System update closes the record.
- **The update that brings r86 is not covered:** the old runner runs it, and a
  record from a runner before r86 does not exist. So a unit takes r86 with the
  app's App update (a daemons job) first, and a System update after that.

## 2026-12-29: r147 and r86 on the Prague Q

The v2.5.0 packages from a local signed repository, as an owner's unit takes them:

1. The App update (a daemons job) brought r86 in 2 min; `ota-missing.json` was
   `{"missing":[]}` afterwards.
2. The System update, 204 changes (systemd 263-r0 to r1, musl, Python 3.14 to 3.15),
   was stopped with `systemctl stop nexusq-ota@system` at its 20th package. The record
   on disk then read `"unverified":{"kind":"system","before":[]}`.
3. apk ran to its end (16:30:29 to 16:36:57). r147's trigger took about 5 s of it, the
   runner's own check about 7 s. The record was closed (`{"missing":[]}`) before the
   unit's stop was, 6 min 35 s after the request.
4. The bridge resumed the job by itself (attempt 2): nothing left to install, `done`.
   `nq-apk-restore --check` clean, `/etc/apk/world` unchanged.
5. A reboot: back in under a minute, no failed unit, full diag without a fault of
   the update (`nq-captures/20261229-164720/`).

No file was lost this time, so the repair itself still has only its tests behind it.

## Open

- Why the loss reproduced in the chroot and not on the Prague Q.

- Replay the chroot runs above (systemd-udevd 262 -> 263 with real apk) with r147.
- A resumed job that finds nothing left to install does not clear the job's
  download cache: 233 MiB stayed in `/var/cache/nexusq-ota` after the trial above,
  until the next update that installs something. `run()` returns from its
  "nothing to install" branch before `_purge_cache()`. Older than r86.

- Report upstream (pmaports systemd packaging, or apk-tools' removal of a path
  through a directory symlink), with the chroot reproduction. Ask Petr first.
- systemd 263_rc1 is a release candidate. The v2.2.0 image ships it, and it
  has not been booted on a Q yet.
- A hand-run `apk upgrade` with no package cache cannot be repaired in the
  trigger. Run `nq-apk-restore --check`, then `apk fix <pkg>`, before
  rebooting.
