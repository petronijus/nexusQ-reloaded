# nexusq-setup

Set up and configure the Nexus Q from its own HDMI screen and a keyboard, or
from any terminal, without the companion app (GitHub issue #10). One wizard
with two faces:

- **Console:** curses. It runs on the HDMI console (tty1), over ssh, on the
  USB serial console, or in a terminal on the desktop.
- **Desktop:** a GTK 3 window on the HDMI desktop (LXQt on labwc).

```sh
nexusq-setup              # the wizard in this terminal
nexusq-setup --gui        # the wizard as a desktop window
nexusq-setup --needed     # exit 0 when this Q was never set up
```

The steps are:

1. **Network.** Join a Wi-Fi network, or keep the current Wi-Fi or Ethernet connection.
2. **Name.** What Spotify, AirPlay and the app show.
3. **LED ring theme.**
4. **Audio output.** Speaker, optical or HDMI.
5. **Volume.**
6. **MQTT for Home Assistant.** Optional; anonymous brokers work.
7. **Finish.**

On a Q that is already set up, the same wizard opens with the current
settings, so it also serves as local settings.

## When it starts by itself

A Q is **fresh** until a setup has finished anywhere: in the app (Bluetooth
setup), on the console, on the desktop or in a terminal. The marker is
`/etc/nexusq/setup.json` (`{"done": true, "via": "...", "at": "..."}`). It is a
symlink into the persist store, so a flash keeps it.

On a fresh Q:

- **HDMI console** (the desktop is off by default): `nexusq-setup-console.service`
  shows the wizard on tty1 instead of the login prompt. A drop-in keeps
  `getty@tty1` away while it runs. When the wizard ends, either way, the login
  prompt comes back.
- **HDMI desktop**: the XDG autostart entry
  `/etc/xdg/autostart/nexusq-setup-firstrun.desktop` opens the wizard
  fullscreen. On a set-up Q it exits at once.
- **Bluetooth setup** (the app) stays available alongside. Whichever finishes
  first ends the others:
  - `nexusq-setupd` watches the marker and leaves setup mode.
  - The console wizard checks every 3 s and steps aside.
  - `nexusq-setup-needed` refuses a new Bluetooth setup window once the Q is set up.

A Q that the app set up before the marker existed (every unit in the field
before nexusq-control r74) has a Wi-Fi profile. The first time the wizard asks,
such a Q is recorded as set up (`"via": "migrated"`), so it never greets its
owner with a first-run wizard after an update.

The launcher **Nexus Q Setup** is in the desktop menu (Settings) and on the
desktop. Use it, or `nexusq-setup` in any terminal, to run the wizard again at
any time.

## Keyboard

Plug a USB keyboard into the micro-USB port through an OTG adapter. The port
switches to host mode on the adapter's grounded ID pin, as stock does
(TWL6030 ID interrupt → MUSB). Unplugging returns it to the USB gadget (network
and serial console to a PC). This path matches stock but has not been tried
with a real keyboard yet; if the keyboard gets no power, the TWL6030 boost is
not reaching the connector and a powered OTG Y-cable is needed. See
`docs/2026-12-01-local-setup-wizard.md` for
what was verified on the device.

| | Console | Desktop |
|---|---|---|
| move | Up/Down (Left/Right on a level) | arrows, Tab |
| confirm | Enter | Enter |
| back | Esc | Esc or Back |
| leave | Ctrl-C | close the window |

## How it works

The wizard runs as whoever sits at the keyboard. Everything privileged is done
by `nexusq-control` on `127.0.0.1:45015`:

- `companion/PROTOCOL.md` §4 for the settings the app also sets.
- **§17** for the local setup methods: `getSetupState`, `scanNetworks`,
  `setWifi`, `getNetworkState`, `finishSetup`. They are served to loopback
  clients only; a LAN client gets `forbidden`.
- Wi-Fi is joined by `nexusq-setupd`'s own `SetupCore`, which the bridge loads
  from its file. So the app's Bluetooth setup and the local one share one
  nmcli implementation and one set of error codes.

| File | What |
|---|---|
| `nexusq-setup` | entry point, options, exit codes (0 finished, 4 left, 2 usage, 3 service unreachable or too old; 1 is a crash) |
| `nexusq_setup/core.py` | bridge client, the step model (`Wizard`), the fresh check |
| `nexusq_setup/flow.py` | the dialogue, written once against a five-question UI interface |
| `nexusq_setup/tui.py` | curses implementation of that interface |
| `nexusq_setup/gui.py` | GTK 3 implementation of that interface |
| `nexusq-setup-console.service`, `getty-tty1-nexusq-setup.conf` | first-run wizard on tty1 |
| `nexusq-setup.desktop`, `nexusq-setup-firstrun.desktop` | menu/desktop launcher, first-run autostart |
| `nexusq-setup.post-install` (= `.post-upgrade`) | puts the desktop icon into an existing home, once |

Why GTK 3 rather than Qt: Alpine has no PyQt6 for armv7, and PySide6 pulls
every Qt6 module (about 300 MB more rootfs and OTA). GTK 3 and PyGObject are
on the image already (blueman, nexusq-setupd), so the desktop face adds
nothing.

## Tests

```sh
just test-py        # among the rest; or:
cd userspace/nexusq-setup && python3 -m unittest discover -s tests
```

- `test_wizard.py`: the client against a real socket; the step model; the
  whole dialogue driven by a scripted UI against a fake bridge.
- `test_cli.py`: `--needed` and the exit codes.
- `test_gui.py`: the GTK window on a private Xvfb (never your desktop).
  Skipped without Xvfb.
- The bridge half: `userspace/nexusq-control/tests/test_local_setup.py`.
- The marker in setupd: `userspace/nexusq-setupd/tests/`.
