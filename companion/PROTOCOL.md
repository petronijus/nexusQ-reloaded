# nexusq-control protocol v1 (companion ↔ device)

The contract between the **device-side control bridge** (`nexusq-control`, runs on the pmOS Nexus Q)
and the **companion app** (cross-platform / Flutter). Both ends implement this document.

Design basis: the reverse-engineered original control RPC (see
`docs/2026-06-30-companion-app-RE.md` §3.1) — we keep its *action/field vocabulary* but replace
the bespoke TLV-over-mutual-TLS mechanism with something single-box-appropriate, since we now own
both ends on a trusted LAN.

## 1. Transport

- **TCP**, line-delimited **JSON** (one compact JSON object per line, `\n`-terminated, UTF-8).
  Chosen over the original TLV framing for debuggability (`nc`/`websocat`-friendly) and trivial
  cross-platform client code.
- Default port **`afd7` → 45015** (decimal; `0xAFD7`, mnemonic "A@home" — avoids the 1100–1120
  range and well-known ports). Configurable.
- One connection carries **requests** (client→device), **responses** (device→client), and
  **events** (device→client, unsolicited). Multiple clients may connect concurrently; the bridge
  fans events to all.
- v1 trust model: **trusted LAN, no auth** (matches the original's effectively-open client side).
  A future `hello`/pairing handshake slot is reserved (§5) but not required in v1.

## 2. Discovery

- **mDNS / DNS-SD**: the bridge advertises **`_nexusq._tcp.local`**, instance name = device name
  (default `"Nexus Q"`), TXT records: `proto=1`, `name=<device name>`, `model=steelhead`,
  `room=<room>`, `id=<stable device id>`.
- The companion browses `_nexusq._tcp` and connects to the resolved host:port.
  (Client note, 2026-08-03: on **iOS** the browse is native Bonjour — NWBrowser via the
  app's `nexusq/bonjour` channel — because raw-socket mDNS needs a restricted Apple
  entitlement; the wire protocol is identical DNS-SD, nothing changes device-side.)
- (Optional/bonus, not v1) also answer the stock §1 UDP beacon so the *original* app could discover
  the device. Deferred.

## 3. Message shapes

All messages are a single JSON object.

**Request** (client→device):
```json
{ "id": 7, "method": "setVolume", "params": { "volume": 42 } }
```
- `id`: client-chosen integer, echoed in the matching response. Omit `id` for fire-and-forget.
- `method`: one of §4. `params`: method-specific object (may be omitted when empty).

**Response** (device→client), correlated by `id`:
```json
{ "id": 7, "ok": true, "result": { "volume": 42, "muted": false } }
{ "id": 7, "ok": false, "error": { "code": "bad_params", "message": "volume out of range" } }
```
Error codes: `bad_request` (a missing or invalid parameter), `bad_params` (what the §14 EQ methods
answer instead), `unknown_method`, `unavailable` (subsystem not ready, e.g.
librespot down), `busy` (another install or apk operation is running), `conflict` (refused in the
current state), `timeout`, `internal`, `forbidden` (a §17 local-setup method asked by a client that
is not on the Q). A section may add its own codes (§8.3, §9.8).

**Event** (device→client, no `id`):
```json
{ "event": "volumeChanged", "data": { "volume": 42, "muted": false } }
```

## 4. v1 methods & events — the minimal remote

Scope v1 = volume/mute + LED theme/brightness + now-playing + state readback. Maps onto the RE'd
vocabulary (`setMasterVolume`/`getMasterMute`/`setBrightness`/`setTheme`/`getPlayState`).

### State
| Method | params | result | Notes |
|---|---|---|---|
| `getState` | — | full state object (below) | one-shot snapshot; the bridge also pushes events on change |
| `subscribe` | `{ "events": ["*"] }` | `{ "subscribed": [...] }` | opt into event stream (default: all) |

**Full state object** (also the shape of `getState.result`):
```json
{ "volume": 42, "muted": false,
  "brightness": 200,
  "theme": "blue", "scene": "waveform",
  "ring": { "on": true, "clockSynced": true,
            "schedule": { "enabled": false, "off": "23:00", "on": "07:00" } },
  "ambient": { "enabled": false, "level": 200, "clockSynced": true,
               "location": { "zone": "Europe/Prague", "lat": 50.08, "lon": 14.43 } },
  "output": "speaker",
  "nowPlaying": { "playing": true, "artist": "...", "track": "...", "album": "...",
                  "artUrl": "...", "source": "spotify", "transport": "spotify-web" } }
```
- `volume` / `muted`: **`null` while the level is not known yet** (control
  **r55**+). The bridge starts before the user session's PulseAudio, so a client
  that asks in the first ~30 s of a boot gets `null`, and a `volumeChanged`
  follows the moment the sink can be read. Until r54 this was a made-up `50`
  that nothing corrected until the next real volume change. A client must keep
  whatever it shows until then; `adjustVolume` / `toggleMute` answer
  `unavailable` while PulseAudio is down rather than act on a guess.
- `output`: id of the active audio output (the current PulseAudio default sink) —
  one of `speaker` (TAS5713 banana terminals) / `spdif` (optical) / `hdmi`.
- `ring`: the LED ring switch and its schedule (control **r52**+, see "LED ring
  on/off" below). **Absent on older bridges** — the app offers the switch only
  when it is present.
- `ambient`: ambient brightness (control **r53**+, see "Ambient brightness"
  below); `brightness` stays the user's slider value (the maximum). Absent on
  older bridges.

### Volume / mute  (→ the active output's PulseAudio sink + nexusqd mute LED, see §6)
| Method | params | result | Event emitted |
|---|---|---|---|
| `setVolume` | `{ "volume": 0..100 }` | `{ volume, muted }` | `volumeChanged` |
| `adjustVolume` | `{ "steps": int }` | `{ volume, muted }` | `volumeChanged` |
| `setMuted` | `{ "muted": bool }` | `{ volume, muted }` | `volumeChanged` — also drives the device mute LED via nexusqd `muted 0\|1` |
| `toggleMute` | — | `{ volume, muted }` | `volumeChanged` — also drives the device mute LED |

Volume/mute act on the **currently-active output's PA sink** (input-agnostic —
follows the selected output, and applies to any input feeding it).

**Slider drags (control r79, app 1.28.3, GitHub #12).** The reply and the
`volumeChanged` come at once, but the bridge writes the sink through one
queue that keeps only the newest level, so a burst of `setVolume` costs a
handful of writes. Every step is still answered with a `volumeChanged`, and
those answers arrive after a dragging thumb has moved on: a client applies no
volume from events while its own drag is on, and until the level it released
on comes back (the companion app waits at most 1.5 s; mute from events always
applies). Clients send drag steps at most every ~100 ms, and the release at
once.

**The scale (control r85).** `volume` is the Q's own percent: 1 is -66 dB, 50 is
-36 dB, 100 is 0 dB, evenly spread in dB between them, and 0 is silence. Until
r84 it was PulseAudio's, which is cubic, so the same number was louder. A client
shows and sends it as it is and never converts it
(`docs/2026-12-28-volume-curve.md`).

**One volume (device r117, control r54).** That sink volume is the Q's only
volume. librespot and shairport-sync drive it through the `nexusq_vol` ALSA
control (`userspace/nexusq-alsa-vol`) and no longer attenuate in software
first. So:
- a Spotify or iPhone slider move arrives here as `volumeChanged`, exactly like
  the knob. Spotify's N % is the app's N %.
- `volume` is never a player's own level. Until r116 the librespot hook wrote
  Spotify's software level into it.
- when the app (or HA, or the knob) moves the volume during an **AirPlay**
  session, the bridge pushes the settled value to the sender. It goes through
  shairport's MPRIS `SetVolume` → DACP, through the exact inverse of
  shairport's curve, so the sender's echo lands where the Q already is. Below
  10 % (the floor of the sender's 60 dB range) nothing is pushed.
- during a **Bluetooth** connection the sender's volume (AVRCP absolute volume)
  and the Q's are one, both ways: a volume key arrives here as `volumeChanged`,
  and a settled change of the Q goes to the sender. On connect the Q's wins.
- **Spotify** is told about every volume change made elsewhere (the dome, Home
  Assistant, the app, a remote) by librespot itself, about half a second after
  the last one (`librespot` r102,
  `../docs/2026-12-29-spotify-hears-the-dome.md`). The app also sends its own
  slider value through the Spotify Web API on release (`PUT /me/player/volume`),
  while Spotify plays here.

### Audio output  (→ PulseAudio default sink + move-sink-input, see §6)
| Method | params | result | Event emitted |
|---|---|---|---|
| `listOutputs` | — | `{ "outputs": [ {id, label, sink, available} ], "active": "<id>" }` | `outputsChanged` — unsolicited, see below |
| `setOutput` | `{ "output": "<id>" }` | `{ output }` | `outputChanged` — also re-emits `volumeChanged` (new sink's level/mute; not while the level is unknown) |

Output ids: `speaker` ("Speaker", TAS5713 banana terminals) · `spdif`
("Optical", optical S/PDIF) · `hdmi` ("HDMI"). Bridges before nexusq-control
r65 sent the first two in Czech ("Reproduktor", "Optický výstup"); the app
(1.27.1+) names the ids it knows itself and shows `label` only for an id it
does not know.

`hdmi` is decided by the CABLE, not by the sink list, because its PulseAudio sink
exists only while HDMI is the selected output (the bridge loads it on demand —
see `91-pulseaudio-hdmi-ignore.rules` for why the card is not auto-probed). So:
nothing plugged into the HDMI port omits the row entirely; a sink whose EDID
declares no audio (a DVI-class monitor) is listed with `available: false`, which
the app renders dimmed; an audio-capable sink is selectable. Selecting it also
starts `nq-hdmi-hold.service`, because HDMI carries audio only inside a running
video stream — so the Q's HDMI video output stays on, black, for as long as HDMI
is the output, which is also what stops a receiver dozing off. Leaving HDMI
releases the output after a grace period (30 min) rather than at once, and
picking HDMI again cancels that, so a short detour to another output does not
send the receiver to a standby the Q cannot wake it from. `setOutput` errors
`bad_request` for an unknown/unavailable id, and `unavailable` when the HDMI
output cannot be brought up (nothing connected, a display that takes no audio, or
PulseAudio failing to open the card).

**`outputsChanged`** carries the whole `listOutputs` payload (`{outputs, active}`)
and is broadcast when the SET of outputs changes — which in practice only HDMI
can do. A client fetches `listOutputs` once when it connects, so without this it
would keep a stale list: switch a receiver off and HDMI is genuinely gone, switch
it back on and it returns. Apply it with the same code as the initial fetch.
`outputChanged` remains the narrower event and still carries only the active id.

Switching the output is **input-agnostic**: the bridge sets the PA default sink (for new streams) **and** moves every existing
sink-input onto it (so a currently-playing stream follows). As a hardware-amp
safety, the class-D TAS5713 amp is powered on only when `speaker` is active and
switched off for `spdif`/`hdmi`.

### LED ring  (→ nexusqd Unix socket `/run/nexusqd.sock`)
| Method | params | result | Event |
|---|---|---|---|
| `setTheme` | `{ "theme": "<name>" }` | `{ theme }` | `themeChanged` — a color theme is a **breathing override** (blue/warm/cool/rose/smoke/off) via nexusqd `breathe R G B` (a manual-layer pulse in the theme hue, always visible); `off` blanks the ring. **Persistent since control r37**: stored in `/etc/nexusq/theme.json` once nexusqd accepted it (since device r116 a symlink into the persist store, so it also survives a flash; the setup wizard's choice is stored there too, setupd r6), reported by `getState.theme` **from the file on every call** (r52), and re-applied to nexusqd at boot; `unavailable` if the file cannot be written (the ring changed, the choice would not survive a reboot) |
| `listThemes` | — | `{ "themes": [ {name, label} ] }` | — |
| `setScene` | `{ "scene": "<name>" }` | `{ scene }` | `sceneChanged` — picks the music-reactive visualisation (waveform/waveformsolid/circles/pointmorph/starfield) via nexusqd `scene 0..4`; shown while audio plays. _(Until r52 it sent `auto` first, which cleared the theme's breathing override.)_ |
| `listScenes` | — | `{ "scenes": [ {name, label, index} ] }` | — |
| `setBrightness` | `{ "brightness": 0..255 }` | `{ brightness }` | `brightnessChanged` + `ambientChanged` — a software scalar applied in nexusqd. **Persistent since r53** (`/etc/nexusq/brightness.json`; it used to reset to 255 on every bridge restart). With ambient on it sets the **maximum** and nexusqd runs the level the sun allows under it |

> nexusqd's LED-command vocabulary (over `/run/nexusqd.sock`) also carries the OTA
> primitives **`progress <pct> [R G B]`** (a determinate ring bar) and
> **`mblink R G B | mblink stop`** (an autonomous mute-LED blink) — driven by the
> bridge during a system update, see **§12.3**. They are not app-facing methods.

#### Ambient brightness  (control r53 · nexusqd r23 · app 1.24.0)
| Method | params | result | Event |
|---|---|---|---|
| `getAmbient` | — | ambient object | — |
| `setAmbient` | `{ "enabled": bool }` | ambient object | `ambientChanged` — also broadcast by the bridge whenever the level moves (at the moment it changes, r57+) |

Ambient object: `{ "enabled": bool, "level": 0..255, "location": { "zone", "lat", "lon" } | null, "clockSynced": bool }` — `level` is what nexusqd runs right now.

- The slider is the **maximum**. The level follows the sun's **elevation** at the
  Q's location (NOAA solar position): the maximum from **+6°** up, **25 %** of it
  from **−12°** (end of nautical twilight) down, a smoothstep between. It never
  goes below `min(maximum, 8)` — it dims, it never switches the ring off (that is
  the ring schedule's job).
- **Location = the Q's time zone**: `/etc/timezone` (or the `/etc/localtime`
  link) looked up in tzdata's `zone.tab` / `zone1970.tab` (Europe/Prague →
  50.08 N 14.43 E). No GPS, no app permission; within a zone the error is a few
  minutes of dusk. A zone with no coordinates gives `location: null`, and
  `setAmbient {enabled: true}` answers `unavailable`.
- **Clock**: until timesyncd has set the clock (`clockSynced: false`) ambient
  holds the maximum — it never dims on a guess.
- **When** (control r57): the scheduler computes the moment the level next
  changes and sleeps until then, at most 30 min: through the day and the night
  it wakes twice an hour, through twilight once per level (about 420 wakes a
  day in Prague in September, against 1440 with the old minute tick). The
  level is **re-asserted** on the LED ring's 30 s beat, which restores it
  after a nexusqd restart and notices NTP setting the clock; nexusqd treats an
  unchanged level as a no-op.
- **Transitions** (nexusqd r24 + control r56): nexusqd takes
  `brightness N [ms]` and fades in perceived lightness. Switching ambient on
  or off fades over 3 s; the scheduler's one-level steps go at once (there is
  nothing between two neighbouring levels to fade through) and a larger step
  fades over 2 s; `setBrightness` (the slider) stays immediate. The first level after a nexusqd start is applied at
  once, and an older nexusqd that refuses the argument gets the level without
  it.
- Errors: `bad_request` (non-bool `enabled`, non-number `brightness`);
  `unavailable` (no location, nexusqd rejected the level — nothing is stored —,
  or the file cannot be written).

#### LED ring on/off  (control r52 · nexusqd r22 · app 1.23.0)
| Method | params | result | Event |
|---|---|---|---|
| `getRing` | — | ring object | — |
| `setRing` | `{ "on": bool }` | ring object | `ringChanged` — **also disables the schedule** (any manual switch does; the times are kept) |
| `setRingSchedule` | `{ "enabled": bool, "off"?: "HH:MM", "on"?: "HH:MM" }` | ring object | `ringChanged` — omitted times keep their stored value; enabling applies the schedule **at once** (the result may already say `on: false`) |

Ring object: `{ "on": bool, "schedule": { "enabled": bool, "off": "HH:MM", "on": "HH:MM" }, "clockSynced": bool }`.

- **Off is not black.** nexusqd's `dark 1` hides everything the ring does on its
  own — the idle screensaver breath, the colour theme, every notification drawn
  on the manual layer (OTA progress bar, BT-pairing spin) and the
  update-available blink on the mute LED — but keeps what answers the user: the
  **music visualiser** and the **volume-knob overlay** still light it. The mute
  LED keeps showing the real mute state.
- **Setup mode lifts it**: the pairing is confirmed by the ring's colour, so
  `nexusq-setupd` holds nexusqd `attend 1` for its session (§8) without touching
  the user's setting.
- **Schedule**: times are the **Q's local time** (`/etc/localtime`), 24 h. The
  off-window is `[off, on)` and wraps midnight when `off` is later than `on`.
  `off == on` is `bad_request`. The bridge switches the ring at the boundary and
  broadcasts `ringChanged` to every client.
- **`clockSynced`** is false until systemd-timesyncd has set the clock
  (`/run/systemd/timesync/synchronized`). The RTC has no backup cell, so after a
  mains unplug the clock is wrong until NTP; until then the schedule **does
  nothing** and the ring keeps its last state.
- **Persistence**: `/etc/nexusq/ring.json` — a symlink into the persist store
  (device r116), so it survives a flash — written atomically through the link
  once nexusqd has accepted the change (the theme's discipline). nexusqd holds `dark` in memory
  only, so the bridge **re-asserts** it every 30 s — which is also what restores
  it at boot and after a nexusqd restart; nexusqd treats an unchanged re-assert
  as a no-op, not as activity.
- Errors: `bad_request` (non-bool `on`/`enabled`, a time not `HH:MM`, `off ==
  on`); `unavailable` when nexusqd rejects `dark` (a nexusqd older than r22) —
  nothing is stored then — or when the file cannot be written.

### Now-playing  (→ per-source backends, see §6)
| Method | params | result | Event |
|---|---|---|---|
| `getPlayState` | — | `nowPlaying` object | `nowPlayingChanged` (pushed on every track/state change from any source) |
| `playPause` | — | `{ playing }` | `nowPlayingChanged`. Routed to whichever source is playing — see `transport` below. `unavailable` when the active source cannot be driven from the device. |
| `next` / `previous` | — | `{ }` | as `playPause` |

#### `transport` — who can drive the current source

Transport is **not a property of the bridge, it is a property of the source that
happens to be playing**, and the three sources differ. `nowPlaying.transport`
says which mechanism applies, so a client never has to hardcode source names:

| value | meaning | what the client does |
|---|---|---|
| `device` | the bridge can drive it | call `playPause` / `next` / `previous` here |
| `spotify-web` | only Spotify's own Web API can | the client drives Spotify directly; the bridge is not involved |
| `none` | nothing is playing, or the source is unknown | disable the controls |

- **AirPlay → `device`.** shairport-sync's metadata pipe delivers the sender's
  DACP-ID, its Active-Remote token and the port to send to (`daid` / `acre` /
  `dapo`), which is enough to send transport commands straight back to the phone.
- **Roon → `device`.** RoonBridge is only an audio endpoint and accepts nothing;
  the commands go to the Roon **Core**, which the bridge talks to as a registered
  extension.
- **Spotify → `spotify-web`.** librespot is deliberately a *pure Connect
  implementation* with no local control interface — verified against upstream:
  its changelog has never carried an API, D-Bus, MPRIS or socket, and the request
  is open as issues #457 and #1473. Upstream's own answer is that control comes
  either from another Spotify client or from the Web API. So the client does that
  and the device is left alone — deliberately, rather than swapping librespot for
  something with a local API.

⚠️ A client should drive `playPause` from `transport`, **never** from `source`.
The mapping above is the bridge's to change (a future Spotify backend would flip
that row to `device` with no client change).

**The companion app implements this from 1.18.0** (`lib/spotify/`): `device` →
these methods; `spotify-web` → Spotify's Web API from the phone, aimed at the Q
by the device name librespot advertises (the same `/etc/nexusq/device.json`
name `getDeviceInfo` returns), after the user links a Spotify account (PKCE, no
secret on the device or in the app); `none`, or a bridge that omits the field
(pre-r33), → disabled controls. See `app/README.md` → "Spotify transport".

### Device info
| Method | params | result |
|---|---|---|
| `getDeviceInfo` | — | `{ name, model:"steelhead", room, serial, id, swVersion, hostname }` — from r64: `id` is the unit's stable identity, `nexusq_<factory WiFi MAC>` (the node_id Home Assistant knows it by; `serial` reads `unknown` on every Q, the device tree carries none), `null` only when the WiFi interface does not exist; `hostname` is the name the Q answers to as `<hostname>.local` |
| `startSetupMode` | — | `{ started: true }` — arms `/run/nexusq-setup.force` and starts `nexusq-setupd` (BT re-provisioning; see §8). Errors `unavailable`. |

## 5. Reserved for later (not v1)
`hello`/pairing handshake + token, multi-room grouping, fixed-volume line-out, sync delay,
calibration, the stock UDP beacon for cross-compat. All extend this same envelope (new
`method`/`event` names) without breaking v1 clients. _(Output routing — speaker/optical/HDMI —
graduated from reserved to implemented: see `listOutputs`/`setOutput` above.)_

## 6. Device-side wiring (informative — see the gap analysis in the RE doc §9)
- **Audio topology** → PulseAudio is the hub: each **input** (Spotify, AirPlay, Roon, USB Audio,
  Sendspin, Bluetooth A2DP) is a PA client, and the **output** is the PA default sink. PA runs in the
  uid-10000 `user` session; the root bridge reaches it via `pactl` with `PULSE_SERVER`/`PULSE_COOKIE`.
- **Volume/mute** → the level goes through `nexusq-volume` (`get` / `set`), which maps the Q's
  0..100 onto the **active output's sink** on the Q's own dB curve
  (`../userspace/nexusq-alsa-vol/nexusq_vol_curve.h`), so the knob is input-agnostic and follows the
  output. Mute is `pactl set-sink-mute`. Mute also sends nexusqd `muted 0|1` so the device **mute
  LED** matches the app (the same LED the hardware mute key lights).
- **Output routing** → `pactl set-default-sink <sink>` (new streams) **+** `move-sink-input` for every
  current sink-input (so a playing stream follows). Known sinks: `alsa_output.platform-sound-tas5713.*`
  → `speaker`, `alsa_output.platform-sound-spdif.*` → `spdif`, an HDMI sink → `hdmi` (usually
  `PULSE_IGNORE`'d). The class-D TAS5713 amp is toggled on/off (`amixer sset Speaker`) so it is silent
  unless it is the active output.
- **LED theme** → a color theme is a **breathing override**: the bridge sends `breathe R G B`
  to `/run/nexusqd.sock`; nexusqd pulses the compositor manual layer (priority 8) in that hue with
  the idle-screensaver throb, **always visible** (over the music visualizer / a blanked screensaver);
  `off` blanks. _(An earlier idle-screensaver-retint design was reverted — invisible once blanked / while music played.)_
  The choice **survives reboots** (control r37): nexusqd's override is in-memory, so the bridge
  persists the theme name in `/etc/nexusq/theme.json` and re-sends the command at boot. A device
  that was never themed has no file and is left on nexusqd's stock idle screensaver. Pre-r37
  bridges forgot the theme on every boot and reported `blue` after their own restart while the
  ring still breathed the old hue.
- **Visualisation** → `scene 0..4` selects one of the 5 music-reactive scenes (priority 9,
  shown while audio plays — **above** the breathing override since nexusqd r18. The theme is the
  ring's idle mood; the scene is what it does while music plays, and the scene yields (alpha 0 →
  the compositor falls through) the moment audio stops, so the theme comes back on its own.
  Below the override, as it was until 2026-09-07, the visualiser could never be seen once a theme
  was set — invisible only because the theme used to be forgotten on every boot).
- **LED brightness** → a nexusqd `brightness` command + a software brightness scalar.
- **LED ring on/off** → nexusqd `dark 0|1`: the compositor renders with a
  priority **floor at the music layer (9)**, so only music (9) and the volume
  overlay (10) can draw; the manual layer (8) and the screensaver (5) stay
  black and the mute-LED update blink is suppressed. `attend 0|1` (setupd)
  lifts the gate while held. The effective gate is `dark && !attend`.
- **now-playing** → each source publishes track/artist/album/art + play state to the bridge:
  `librespot --onevent <hook>` for Spotify, shairport-sync's metadata pipe for AirPlay, the Roon
  Core for Roon. **Transport is per-source and advertised as `nowPlaying.transport`** (see §5):
  AirPlay via DACP and Roon via the Core are driven by the bridge; Spotify is driven by the client
  against Spotify's Web API, because librespot has no local transport API by design.
- **state readback** → the bridge owns current state (nexusqd's `status` is unimplemented); it
  caches what it sets + what librespot/ALSA report.

The bridge is a small standalone daemon (keeps the nexusqd render loop lean); it owns the LAN
socket + mDNS + ALSA + librespot glue and talks to nexusqd over the existing Unix socket.

## 7. NFC tap-to-send (out-of-band — NOT over this TCP protocol) — v1.7.0

Separate from the LAN control channel above: when you **tap the phone on the Q's
dome**, the Q sends a short UTF-8 text to the phone over **NFC**, shown as a SnackBar
in the app. This does not use the TCP/JSON envelope; it is a distinct NFC APDU link.

- **Direction / roles: reverse-HCE.** The PN544 (2011) can't host-card-emulate (its
  card-emulation RF path needs a hardware Secure Element this device lacks) and Android
  Beam is gone, so the **phone runs a HostApduService (HCE)** and the **Q is the ISO-DEP
  reader** (device daemon `nexusq-nfc-send`). Data flows **Q → phone** as APDUs.
- **AID:** `F0010203040506` (custom, category `other`).
- **Wire protocol (both ends implement exactly this):**
  1. `SELECT` by AID: `00 A4 04 00 07 F0 01 02 03 04 05 06 00` → phone answers `90 00`
     iff the AID matches (else `6A82`).
  2. Payload: `80 10 00 00 <Lc> <Lc UTF-8 bytes>` → phone extracts the text, shows it,
     answers `90 00`. Unknown INS → `6D00`.
- **App side:** `NqHceService` (HostApduService) + `apduservice.xml` — note
  **`android:shouldDefaultToObserveMode="false"`** (Android 15 otherwise defaults HCE to
  observe-mode and never answers), `requireDeviceUnlock/ScreenOn="false"`. `HceBridge`
  persists the last message with **`.commit()` (not `apply()`)** and hands it to Flutter;
  `MainActivity` claims `setPreferredService` while foreground; `HceListener` renders it.
- **Requires** the companion app **installed + foreground**, screen on; **tap and hold
  steady ~5–10 s** (the reader's RATS activation NOKs if the phone moves).
- **Payload** (since step-1 onboarding): compact JSON connection info, rebuilt per tap:
  `{"v":1,"bt":"<BT MAC>","host":"<hostname>","ip":"<LAN IPv4>"|null,"prov":true|false}`.
  `ip` is the wlan0 address, else eth0's when the default route goes through it (a Q on
  Ethernet, device r139; never eth-direct's 10.42.0.2); `prov` is true when a Wi-Fi
  profile exists, or when setup has finished (`/etc/nexusq/setup.json`) and the Q is on a
  wired home network — the rule `nexusq-setup-needed` follows.
  The app parses it: `prov=false` → jump into the setup wizard and connect over BT to `bt`;
  `prov=true` → connect over LAN to `ip` (fallback `<host>.local`). A non-JSON payload is
  still displayed as a plain text SnackBar (`NQ_NFC_MESSAGE` override, older devices).
- Full design + the enabling kernel fix: `../docs/2026-07-08-nfc-tap-to-send-reverse-hce.md`.

## 8. Setup transport (BT provisioning) — v1.8.x onboarding

A **second transport for the same envelope** (§3), used only before the device has a
WiFi profile: the companion app carries the device through WiFi join + naming over
**Bluetooth RFCOMM** instead of the LAN TCP socket of §1. Implementation:
`userspace/nexusq-setupd/nexusq-setupd` (device side); the app's Kotlin BT RFCOMM
platform channel is the client (see the onboarding plan, Task 5/Task 9–10).

> **Client availability (2026-08-03):** RFCOMM restricts this transport to the
> **Android** app — iOS has no public BT Classic RFCOMM API (SPP is MFi-gated), so
> the iOS app hides the setup entry point. A future **BLE GATT** carrier for the
> same envelope (device-side BlueZ) is the recorded candidate to lift that.

### 8.1 Transport

> ✅ **Bonded + encrypted (2026-07-15, v1.9.0 — released, hardware-accepted).** The
> transport requires authentication: the setup link is a **bonded, encrypted** ACL,
> so the **WiFi PSK never crosses the air in cleartext** (verified: 0 PSK lines in
> the journal). The bond is created by the phone **before** the socket opens
> (§8.6) and **also serves A2DP** — one pairing for both.
>
> _(History: rc3, 2026-07-14, briefly ran **insecure/unbonded**
> `RequireAuthentication=False` as a workaround for a pairing failure **wrongly**
> attributed to a BCM4330 hardware limit. That attribution was WRONG — bonding +
> A2DP work on this controller — and the workaround is **retired**. It was in fact
> **stock parity**: stock never bonded during onboarding and accepted a cleartext
> PSK. We moved beyond stock deliberately. See
> `../docs/2026-07-15-bt-onboarding-root-caused-blueman-agent-and-bond-first.md`.)_

- **BlueZ Profile1 RFCOMM server.** `nexusq-setupd` registers `org.bluez.Profile1`
  with `ProfileManager1.RegisterProfile`, UUID **`8e1f0cf7-508f-4875-b62c-fcd67e2f3d3a`**,
  fixed **channel 22**, `Role: server`, **`RequireAuthentication: true`**,
  `RequireAuthorization: false`.
  - **Channel 22** (was 3): a server-role ext profile only starts its RFCOMM
    listener when a `Channel` is given; **channel 3 collided with the Headset
    profile** (`rfcomm_bind` "Address in use" → the server never started). 22 is clear
    of the Q's audio/PBAP stack (3,9,10,13–17). The app resolves the channel via SDP
    by UUID, so the exact number only has to be free and stable.
  - **`RequireAuthentication: true`** means BlueZ only hands the daemon the RFCOMM
    fd over an **encrypted, bonded** ACL link — established by the Just-Works
    pairing of §8.6. The phone connects with the **secure**
    `createRfcommSocketToServiceRecord`, and **must already be bonded** when it does
    (§8.6 — letting the socket bond on demand is a documented trap).
- BlueZ delivers each incoming connection as a **file descriptor** via
  `Profile1.NewConnection(device, fd, properties)`; the daemon wraps it in a
  `socket.socket(fileno=...)` and runs one reader thread per connection
  (`_client_loop`).
- **Framing: the same newline-JSON envelope as §3** — one compact JSON object per
  line, `\n`-terminated, UTF-8, request/response/error shapes identical to §3
  (`{"id", "method", "params"}` → `{"id", "ok": true, "result"}` /
  `{"id", "ok": false, "error": {"code", "message"}}`). `id`-less requests are
  fire-and-forget (no response line), matching §3. There is no `event` push channel
  in v1 of the setup transport — every result is a direct response.
- No app-layer auth beyond the BT link encryption above: v1 trust model is
  "whatever bonded over BT during the setup window," mirroring §1's "trusted LAN,
  no auth" for the same reason (single-user appliance, time-boxed exposure — see
  the accepted-risk note in §8.6). No app-layer ECDH is needed for the PSK: the
  bonded link already encrypts it.

### 8.2 When it runs

`nexusq-setupd.service` (`Type=simple`, `Restart=on-failure`, `RestartSec=3`) is
gated by `ExecCondition=/usr/bin/nexusq-setup-needed`, which exits 0 (run) when:
- `/run/nexusq-setup.force` exists, **or**
- a **SUCCESSFUL** `nmcli -t -f TYPE connection show` lists no `802-11-wireless`
  NetworkManager connection profile (fresh/unprovisioned boot), **and** the Q is
  not one that already finished setup and is on a cable (`"done": true` in
  `/etc/nexusq/setup.json` together with an Ethernet port that has carrier, §17).

and exits 1 (skip) otherwise.

> 🔒 **This check FAILS CLOSED (setupd r4, v1.9.0).** nmcli's **exit code is
> load-bearing**: an earlier version piped it straight into `grep -q` and discarded
> it, so "nmcli failed / NetworkManager is not up yet" was indistinguishable from
> "there is no WiFi profile" → exit 0 → a **provisioned** device arms setup mode and
> advertises itself **discoverable + pairable**. The agent auto-accepts by design
> (§8.6 — nothing attached to this appliance can answer a prompt), so that transient
> hands a passer-by a bond. **Anything other than a successful nmcli listing no wifi
> profile assumes provisioned and stays out of setup mode**; the cost of being wrong
> that way is one `startSetupMode` to re-enter setup, versus an open pairing window
> on a live device.

Two entry points follow from this:
- **Unprovisioned boot**: no WiFi profile → the condition is satisfied on every
  boot until `setWifi` succeeds and creates one.
- **On demand**: the LAN bridge's `startSetupMode` (§4, Device info table) touches
  the force flag and runs `systemctl start nexusq-setupd.service` — re-enters setup
  mode even on an already-provisioned device (re-pairing/reconfiguration).
- **Crash re-arm**: `_run_transport()` writes the force flag itself at the top of
  its own run (not just `startSetupMode`), so `Restart=on-failure` re-running
  `ExecCondition` after a crash still finds it set and restarts — a daemon bug
  mid-wizard (e.g. after `setWifi` already created a profile) does not strand the
  user outside setup mode. The flag is unlinked only on a **clean** exit (idle
  timeout or `finishSetup`); a crash leaves it for the restart to consume.
- **Inactivity timeout**: `NEXUSQ_SETUP_TIMEOUT` (default **600 s**) since the last
  `core.touch()` (i.e. the last handled request) → the GLib main loop quits and the
  daemon exits cleanly — **but only if the device is already WiFi-provisioned**. If
  it is still unprovisioned when the timeout fires, leaving setup mode would strand
  the device (nothing re-arms it until a reboot), so the daemon **stays discoverable
  and keeps spinning** and resets its activity clock instead of exiting (v1.9.0-rc3,
  2026-07-14).
- **Clean-exit cleanup** (in the `finally` around `loop.run()`, always runs):
  `Discoverable` set back to `false`; the LED ring returns to `auto` **unless** a
  theme was chosen via `setTheme` during this session (in which case `finishSetup`
  already applied it and it is left alone); `/run/nexusq-setup.force` unlinked.

### 8.3 Methods

Same request/response shapes as §3. Errors use codes analogous to §3's
(`unknown_method`, `unavailable`, `internal`) plus setup-specific codes
`bad_request`, `wrong_password`, `not_found`, `timeout` for malformed params /
WiFi-join failures.

> Note: the setup daemon's code for malformed params is spelled `bad_request`
> (the implementation's exact string) — not §3's `bad_params`.

| Method | params | result | Errors |
|---|---|---|---|
| `getDeviceInfo` | — | `{ model:"steelhead", btMac, swVersion, provisioned: bool, proto: 1 }` | — |
| `confirmColor` | — | `{ "rgb": [r,g,b] }` — drives the LED ring solid in the pairing color (§8.4) via nexusqd `set R G B` | `unavailable` (nexusqd unreachable) |
| `scanNetworks` | — | `{ "networks": [ {ssid, signal, security} ] }` — deduped by SSID (strongest kept), `security` is `wpa-psk` or `open` | `unavailable` (nmcli scan failed) |
| `setWifi` | `{ ssid, psk?, security?: "wpa-psk"\|"open", hidden?: bool }` | `{ ok: true, ip, mdns }` — `ip` is the joined `wlan0` IPv4 (or `null`), `mdns` is `"<hostname>.local"` | `bad_request` (no ssid / wpa-psk without psk), `wrong_password`, `not_found`, `timeout`, `internal` (profile create/other nmcli failure) |
| `getNetworkState` | — | `{ "state": "idle"\|"associating"\|"online", "ip"? }` — `ip` present only when `state:"online"` | — |
| `setName` | `{ name, room?: string }` | `{ name, room, hostname, mdns }` — `hostname` is the sanitized form of `name` (§8.5), `mdns` is `"<hostname>.local"`; also sets the system hostname and restarts `nexusq-control`(+`librespot` if the user session exists) so the new name is re-advertised | `bad_request` (missing/blank name, or non-string room), `internal` (hostname change failed) |
| `setTheme` | `{ theme: "blue"\|"warm"\|"cool"\|"rose"\|"smoke"\|"off" }` | `{ theme }` — applies the color theme's `breathe`/`off` nexusqd command immediately and remembers it for `finishSetup` | `bad_request` (unknown theme), `unavailable` (nexusqd rejected the command) |
| `finishSetup` | — | `{ done: true }` — green success breathe, 2 s hold, then the chosen theme (or `auto` if none was set) via nexusqd; marks the session finished, which ends the RFCOMM loop and triggers the clean-exit lifecycle (§8.2) | `bad_request` (**not wifi-provisioned yet** — see below) |

> **`finishSetup` is REFUSED unless WiFi is already joined** (v1.9.0, setupd r4). Accepting
> it unprovisioned was a trap: `finished` makes the daemon exit **0**, so
> `Restart=on-failure` does **not** restart it and nothing re-arms setup mode until a
> reboot — **the device is stranded off-network with the wizard gone**. (Same hazard
> the idle-timeout path already guards, §8.2. The app reached this state live on
> 2026-07-15.)

`setWifi` validates everything (ssid/psk/security) **before** any side effect
(LED, profile delete/create), so a malformed request can never destroy an
existing WiFi profile before failing. The network is joined under a staging
profile that replaces `wifi` only once it is up (setupd r9). On a join failure
setupd deletes the staging profile and brings the previous network back up.
WiFi credentials (`psk`) are never logged, and are never allowed into an error
`message` string (nmcli subprocess errors are classified via `classify_nm_error`,
never stringified raw).

### 8.4 Pairing-color contract

`confirmColor` is the visual pairing check: the app and the device independently
derive the **same** color from the device's BT adapter MAC and the user confirms
they match. Contract + cross-language (Python/Dart) test vectors:
`companion/pairing-color-vectors.json`.

Algorithm (one-liner): `hue = ((mac[4] << 8) | mac[5]) % 360`; `rgb = hsv_to_rgb(hue,
s=1.0, v=1.0)`, channels rounded to the nearest int (0–255) — i.e. the last two MAC
octets pick a fully-saturated hue around the color wheel.

### 8.5 LED choreography

The `spin` command takes an optional rotation speed (`spin R G B [rev_per_s]`,
nexusqd r10) so setup phases read as distinct rates (default 0.75 rev/s).

| Phase | Command | Trigger |
|---|---|---|
| Setup mode active / idle-waiting | `spin 0 153 204` (stock `#0099CC` "starting up" rotating dot, default rate) | daemon start (`_run_transport`) |
| Pairing confirmation | `set R G B` (solid, the pairing color) | `confirmColor` |
| Joining WiFi ("working on it") | `spin 0 153 204 0.4` (same blue, **slow**) | top of `setWifi` |
| WiFi joined ("got it!") | `spin 0 220 60 1.6` (**fast green**), briefly, before the wizard moves on | `setWifi` success |
| WiFi join failed | `spin 220 30 30 0.5` (**slow red**, persists until the next attempt re-sends the slow-blue) | any `setWifi` join failure (`_fail_join`) |
| Theme chosen mid-wizard | `breathe R G B` / `off` (per `THEME_CMDS`) | `setTheme` |
| Setup complete | `breathe 0 200 0` (green), held 2 s, then the chosen theme or `auto` | `finishSetup` |
| Setup abandoned (idle timeout, no `finishSetup`) | `auto` | clean-exit cleanup (§8.2) |
| **Pairable OUTSIDE setup** (a manual/anomalous exposure) | `spin 0 153 204` / `auto` | **`nexusq-btagent`**, not setupd (v1.9.0) |

> **The pairing-exposure indicator** (`nexusq-btagent`, 2026-07-15). The invariant
> is **`Pairable == Discoverable`**, so the ring is honest device-wide:
> **spinning blue ⇔ anyone can pair with this Q.** (`Pairable`, not `Discoverable`,
> gates bonding — discovery only affects *inquiry*, and anyone who already knows the
> address can bond a non-discoverable but pairable adapter.) **Ownership rule:**
> btagent only touches the ring when **it** took it — i.e. the adapter became
> discoverable while setupd was *not* running — and never releases a ring it did not
> take, so it cannot wipe the theme `finishSetup` applied. During setup the table
> above (setupd) owns the ring.

### 8.6 Pairing: Just-Works, bond-first — and the accepted risk

**`nexusq-setupd` registers NO agent.** The system's single, **permanent**
`NoInputNoOutput` BlueZ `Agent1` is **`nexusq-btagent`** (a separate package,
running for the whole uptime — A2DP needs a bond long after setup exits). Full
rationale: `../userspace/nexusq-btagent/README.md`.

**Why not a setup-scoped agent (2026-07-15 root cause).** SSP picks its pairing
model from **both** ends' IO capabilities:

| Phone | Nexus Q | Model | Prompt? |
|---|---|---|---|
| DisplayYesNo | `NoInputNoOutput` | **Just Works** | none — bonds silently |
| DisplayYesNo | `DisplayYesNo` | **Numeric Comparison** | **both ends must confirm** |

`blueman-applet` registered a **DisplayYesNo** agent → the second row → an
unanswerable Confirm/Deny dialog on the HDMI desktop (**nothing attached to the Q
can click it**) → every bond timed out (mgmt `0x0e`). And because
`RequestDefaultAgent` is **last-writer-wins**, two agents race for the default
slot. Hence: exactly **one** agent, device-wide (blueman-applet is suppressed since
device r47), and setupd defers to it.

> ⚠️ **Client contract: the phone MUST bond BEFORE opening the socket.**
> Call `createBond()` and wait for `BOND_BONDED`, *then*
> `createRfcommSocketToServiceRecord`. Letting the socket bond **on demand** fails:
> Android's implicit bond against an unbonded Just-Works peer forms and immediately
> collapses (`bonding_attempt_complete status 0x5` → `0x0e`), no link key is ever
> written, RFCOMM never reaches setupd — and Android reports the **misleading
> "incorrect PIN"** toast, *even though no PIN exists in a Just-Works flow*.

**Accepted risk.** The agent auto-accepts everything (`RequestConfirmation`,
`RequestAuthorization`/`AuthorizeService` are no-ops returning success) — for an
input-less appliance that is the only workable model. Accepted as-is:

- **The exposure window is bounded and VISIBLE.** The ring spins blue exactly while
  the Q is pairable. (`Pairable`, **not** `Discoverable`, is what gates bonding —
  bluez leaves `Pairable=true` forever by default, so a ring driven by
  `Discoverable` alone would be a *lie*: dark while still bondable.) The setup session
  self-terminates after 600 s of inactivity (§8.2) and `finishSetup` closes the
  window (`enforcing Pairable=False`).

  > **(was `Pairable == Discoverable` in v1.9.0, now `ring ⇔ Pairable` as of
  > v1.10.0 / 2026-07-15)** — the mirrored invariant was keyed on the wrong
  > property and silently broke OUTBOUND bond persistence. `Pairable` is now off
  > at rest and the ring keys off it directly. See **§9.7**.
- It is **beyond stock parity, not a regression**: the original Nexus Q onboarding
  never bonded at all and sent the PSK in cleartext. We bond and encrypt.
- It is **acceptable for a single-user appliance**: no persistent multi-user trust
  boundary outside the setup window.
- **The residual risk**: a hostile actor within BT range during an active pairing
  window could bond silently, since the agent never prompts. Mitigated by (a) the
  **LED visual-confirm step** (§8.4/`confirmColor`) — a rogue device that pairs but
  can't produce the matching ring color is caught there — and (b) the **short,
  now visibly-indicated exposure window**.

### 8.7 Relationship to NFC (§7)

The NFC tap payload (§7) is how the app discovers *which* transport to use: it
decodes `{"v":1,"bt":"<BT MAC>","host":..., "ip":..., "prov": bool}` and when
`prov` is `false` (no WiFi profile yet), it connects over BT RFCOMM to `bt` using
this §8 transport to run the setup wizard; when `prov` is `true` it instead
connects over the LAN using §1–§4. NFC itself carries no setup-transport
traffic — it only hands the app the address to dial.

## 9. Bluetooth (pairing, both directions) — v1.10.0

The Q has **no screen and no input device**. The app is therefore not a convenience
on top of a settings panel — **it IS the Q's Bluetooth settings panel**. There is no
other way to pair anything to this device.

Two directions, and they are **different flows, not variants of one**:

| Direction | Who initiates | Example | Method |
|---|---|---|---|
| **Inbound** | the phone | a phone pairs for music (A2DP) | `startPairing` → the phone does the rest |
| **Outbound** | **the Q** | the Q pairs a **mouse / keyboard** | `startBtScan` → `pairBtDevice` |

A mouse never connects *to* us: nothing about waiting makes it appear. We must
discover it and call `Pair()` on it. Hence the separate scan/pair vocabulary.

### 9.1 Wiring

`nexusq-control` is **stdlib-only by standing rule** and cannot speak D-Bus, so every
method below is forwarded over a Unix socket to **`nexusq-btagent`**
(`/run/nexusq-btagent.sock`, mode **0600**, newline-JSON), the one component that
owns BlueZ. The bridge is the app's endpoint, not a second Bluetooth stack. btagent's
error codes are already this protocol's vocabulary (`not_found`, `pair_failed`,
`unavailable`, `unknown_method`) and pass straight through; an unreachable socket is
`unavailable`.

> ℹ️ **Reliability (v1.10.1, btagent r4):** the listening socket is opened **once** at
> startup, not per reconcile tick. A prior bug reopened it every 10 s, leaking one fd
> per tick until btagent exhausted its fds (~1024) and crashed with the socket file
> removed — the app then saw every BT call fail as `unavailable`
> (*"bluetooth agent unreachable: No such file or directory"*) every ~3 s while the
> TCP connection itself stayed healthy. `start_control()` is now idempotent.

### 9.2 `bonded` vs `paired` — **`paired` alone LIES**

> ⚠️ **Read `bonded`, never `paired`, to answer "will this survive a reboot?"**

Measured A/B on a real Logitech MX Master 4, same agent, one variable (2026-07-15):

```
Pairable: no   ->  pair "succeeds", Bonded: no,  NO keys stored, gone on restart
Pairable: yes  ->  pair succeeds,   Bonded: yes, [PeripheralLongTermKey] +
                   [IdentityResolvingKey] on disk, SURVIVES restart
```

`Paired: true` with `Bonded: false` is a device that pairs, connects, genuinely
types — and evaporates on reboot. `pairBtDevice` returns both; the app must treat
`bonded: false` as a failure to persist. Full chain: §9.7 and
`../userspace/nexusq-btagent/README.md`.

### 9.3 The pairing window

`startPairing` opens a **bounded, visible** window: the adapter goes `Pairable` +
`Discoverable`, and the ring spins stock blue exactly while it is open.

- **Default 120 s** (`WINDOW_TIMEOUT`) — stock steelhead's own `DiscoverableTimeout`,
  verified in its `/system/etc/bluetooth/main.conf`. `secs` is clamped to 1–600.
- **bluez's own timer closes it**, not ours — so the window still closes if btagent
  is killed mid-window. (Verified 2026-07-15: `openWindow(30)` → open at t+10/t+20,
  **CLOSED at t+30/t+40**. This was FALSE earlier: our own 10 s reconcile tick
  rewrote `DiscoverableTimeout` and restarted the countdown each pass — fixed.)
- **`Pairable` is off at rest.** An outbound pair OPENS A WINDOW like everything
  else — one mechanism for both directions (§9.7).

### 9.4 Methods — inbound

| Method | Params | Result |
|---|---|---|
| `startPairing` | `{ secs?: 120 }` | `{ pairing: true, timeout }` — opens the window; emits `pairingChanged` |
| `stopPairing` | — | `{ pairing: false }` — closes it early; emits `pairingChanged` |
| `getPairingState` | — | `{ pairing: bool }` — reads `Adapter1.Pairable` live (not a cached flag) |

### 9.5 Methods — outbound (scan / pair a peripheral)

| Method | Params | Result |
|---|---|---|
| `startBtScan` | `{ secs?: 25 }` | `{ scanning: true, timeout }` — clamped 5–60 |
| `stopBtScan` | — | `{ scanning: false }` |
| `listBtScanResults` | — | `{ devices: [Device] }` |
| `pairBtDevice` | `{ mac }` | `{ paired, bonded, connected }` — **async**, up to ~100 s |
| `removePairedDevice` | `{ mac }` | `{ removed: true }` — emits `pairedDevicesChanged` |
| `connectBtDevice` / `disconnectBtDevice` | `{ mac }` | `{ ok: true }` — emits `pairedDevicesChanged` |
| `listPairedDevices` | — | `{ devices: [Device] }` |

**`Device`**: `{ mac, name, kind, paired, bonded, connected }`, where `kind` ∈
`keyboard` · `mouse` · `input` · `headphones` · `audio` · `phone` · `computer` ·
`other`.

**A scan self-stops.** A permanently scanning radio hurts BT/WiFi coexistence on this
shared BCM4330 antenna — and WiFi is the app's own transport. Discovery also cannot
be fire-and-forget: it **only lives while a client holds it** (measured: a detached
`bluetoothctl scan on` dies instantly — `Discovering: no`, 0 devices). That is why
discovery lives in btagent (long-lived, on D-Bus), not in the bridge.

**`pairBtDevice` owns its own discovery.** BlueZ forgets an unpaired device object
shortly after discovery stops, so the object from the user's scan is usually **gone**
by the time they tap Pair (measured: `Pair` → `UnknownObject`). `pair` therefore
re-discovers the target itself (25 s) rather than trusting a previous scan. It is
async because `Pair()` takes seconds and **our own `Agent1` must answer DURING it** —
a synchronous call would deadlock the very agent that completes the pairing.

### 9.6 What the app may show — two measured traps

- **BLE peripherals have NO Class of Device.** The MX Keys / MX Master report
  `class=none`. A CoD-based device-type rule — this design's first draft — would have
  hidden Petr's keyboard and mouse from the app **entirely**. `device_kind()` reads
  **`Icon` → `Appearance` (0x03c1 keyboard / 0x03c2 mouse) → `Class`**, in that order:
  BlueZ already derives `Icon` from CoD *or* the BLE Appearance, so it is the right
  primary source.
- **`Alias` can never answer "does this have an identity".** BlueZ **synthesises
  `Alias` from the ADDRESS** (`"6B-64-CB-F3-81-98"`) when a device has no name, so it
  is never empty. Only a real `Name` counts (or an alias that differs from the
  address = user-set). Without this filter a scan returns a wall of the neighbours'
  anonymous BLE beacons (**~38 in 25 s**, measured).
- **A scan MAC is not a stable identity.** BLE devices change address between
  pairings/channels — the MX Master exposed `…74:F4`, `:F5`, `:F6`, `:F7` on different
  channels. Do not persist a scan MAC as a device's identity.

### 9.7 Why `Pairable` must be ON for an outbound pair (root cause, 2026-07-15)

The `Pairable == Discoverable` invariant shipped in v1.9.0 was based on the **wrong
property** and silently broke **outbound** bonding. Chain, measured from
`bluetoothd -d` (not read from source):

1. The key **ARRIVES** — `new_long_term_key_callback() … new LTK … enc_size 16`.
2. BlueZ only **persists** a key the kernel marked **`store_hint`**.
3. The kernel only marks it so when **both** sides set the SMP **bonding bit**.
4. Our side only sets that bit under **`HCI_BONDABLE`** — which is exactly
   **`Adapter1.Pairable`**.

So a mouse paired at rest (`Pairable: no`) reports success, connects, genuinely
types, and is **gone after a reboot**. Inbound never hit this because setup opens a
window first.

> **Turning `Pairable` on is not a concession to minimise — it is what makes a bond
> durable.** The ring now keys off `Pairable` (the only property that gates pairing),
> `Pairable` is off at rest, and an outbound pair opens a window like everything else.

This **supersedes** §8.6's `Pairable == Discoverable` wording and the spec's §4.1.

### 9.8 Errors

`pair_failed` (BlueZ refused/aborted the bond, or the target never appeared within
the 25 s discovery deadline — usually "is it in pairing mode?"), `not_found`
(unknown MAC on remove), `unavailable` (btagent socket unreachable, bluetoothd down,
or Connect/Disconnect refused), `bad_request` (missing/invalid `mac`).

## 10. Desktop on demand — v1.10.0

The HDMI desktop idles the GPU/display path and heats the sphere, so it is
**on-request**, not always-on. Composed with §9: pair a keyboard + mouse, switch the
desktop on → the appliance is a computer.

| Method | Params | Result |
|---|---|---|
| `getDesktop` | — | `{ desktop: bool }` — live `systemctl is-active tinydm.service` |
| `setDesktop` | `{ on: bool }` | `{ desktop: bool }` — emits `desktopChanged` |

### 10.1 The `user` linger is a PREREQUISITE, not a detail

The desktop is `tinydm.service` → labwc in **`session-c1.scope`**. PulseAudio and
librespot are **user units under `user@10000.service`** — a *different* cgroup.

> Without linger, the user manager exists **only because of the graphical session** —
> so stopping the desktop would **kill the music**.

`device-google-steelhead` **r48** bakes `/var/lib/systemd/linger/user`, which
decouples them. Verified live 2026-07-15: with linger, `systemctl stop tinydm` leaves
**pulseaudio + librespot active, both sinks present**.

### 10.2 `setDesktop` uses a 60 s deadline

Stopping the desktop **churns logind** hard enough that ssh auth (`pam_systemd`) hung
for ~a minute during 2026-07-15 testing. It recovered on its own — but a snappy
timeout here would report a false failure, so `set_desktop` allows 60 s.

## 11. Streaming service toggles — v1.11.0 (USB Audio added post-v1.11.0)

Each streaming INPUT is an independent uid-10000 systemd USER unit, so the box can
run only what its owner wants — one runs only Spotify, another only Roon+AirPlay —
and nothing runs unless switched on (the resource policy: an off service costs no
memory or CPU). The choice is **persistent** across reboots. The inputs are Spotify,
AirPlay, Roon, **USB Audio** (the Q as a USB DAC) and **Sendspin** (Music
Assistant's player).

| Method | Params | Result |
|---|---|---|
| `listServices` | — | `{ services: [{ id, name, on }] }` |
| `setService` | `{ id: string, on: bool }` | `{ id, name, on }` — emits `servicesChanged` (the full list) |
| `serviceLog` | `{ id: string, lines?: int (≤1000, default 200) }` | `{ id, name, lines: [string] }` — recent journal, newest last, ANSI stripped |

`serviceLog` reads the SYSTEM journal by `_SYSTEMD_USER_UNIT=<unit>` (a root
service can't attach to the uid-10000 user journal — `journalctl --machine …
--user` refuses non-root — but the user unit's records are tagged there).

Service ids → units: `spotify` → `librespot.service`, `airplay` →
`shairport-sync.service`, `roon` → `roon.service`, `usbaudio` →
`nexusq-uac2-in.service` (the UAC2 USB-DAC loopback; **post-v1.11.0**), `sendspin` →
`sendspin.service` (Music Assistant's Sendspin player; **control r83+**). (The HDMI
desktop stays on its own §10 `setDesktop` — a system unit with different,
non-persistent semantics.) Each entry carries a **`vendor_on`** flag: `spotify`
and `airplay` are vendor-default-ON; `roon`, `usbaudio` and `sendspin` are default-OFF (see §11.2).

### 11.1 `on` is `is-active`, not `is-enabled`

`on` is the unit's **`systemctl --user is-active`**. `is-enabled` is deliberately
NOT used: it reports `disabled` for BOTH a vendor-enabled *running* unit
(`librespot`/`shairport`, enabled via a `/usr/lib` `default.target.wants` symlink)
AND a genuinely-off unit (`roon` at rest) — it cannot tell them apart. Only
`is-active` distinguishes them (measured 2026-07-17). Because the on/off actions
below keep active-state and boot-state in sync, `is-active` also reflects the
persistent choice after a reboot.

### 11.2 ON = `enable --now`; OFF = `mask --now` or `disable --now`

- **ON**: `systemctl --user unmask <u>` (clear any prior off — `enable` refuses a
  masked unit) then `enable --now`. Runs now AND on boot.
- **OFF, `vendor_on` services** (`spotify`, `airplay`): `systemctl --user mask
  --now`. Stops now AND won't start on boot. `mask` (not `disable`) is required:
  `librespot`/`shairport` ship **default-ON** via a
  `/usr/lib/systemd/user/default.target.wants` **vendor** symlink that a plain
  `disable` cannot remove; a `mask` in the user's own config
  (`/home/user/.config/systemd/user`) overrides it.
- **OFF, default-OFF services** (`roon`, `usbaudio`, `sendspin`): `systemctl
  --user disable --now`, which stops the unit cleanly (`mask --now` would mask it
  before the stop and leak a module it loaded).

Since device r103 (2026-09-19) `/home/user/.config/systemd` is bind-mounted from
the per-unit persist store on the `cache` partition, so the choice also survives a
**reflash** (`../docs/2026-09-19-the-flash-that-forgot-the-unit.md`).

The control bridge runs as root and reaches the uid-10000 manager via
`systemctl --machine=user@.host --user` (linger keeps that manager up — §10.1).
Toggling a service that is mid-playback stops it (expected — turning it off means
off); a Roon zone re-announces and reconnects when switched back on.

## 12. OTA — the Q can be updated over the air via the app — v1.11.x

The Nexus Q **can be updated over the air via the app**, no reflash, no adb, no ssh.
There are **two tracks**, surfaced in the app's Settings as **two Update items**:

- **§12a — App update (daemons):** the four small daemons — `nexusq-control`,
  `nexusqd`, `nexusq-btagent`, `nexusq-setupd` (`OTA_PACKAGES`) — versioned together
  with the phone app as the "companion system" (`checkNexusUpdate` /
  `installNexusUpdate`). This is what the phone-app **App update** item drives on the
  device side.
- **§12b — System:** the "apt upgrade" of the whole appliance — **every** upgradable
  package (base musl/systemd/python + our config + daemons), **minus the kernel**
  (`checkSystemUpdate` / `installSystemUpdate`).

> The app's **Update cluster is two items**: **App update** (phone app + device daemons,
> whichever is newer, merged notes) and **System** (kernel version read-only + every
> package). Install order for App update = **device daemons first, then the phone app**
> (installing the app restarts the phone, so it goes last, onto an already-updated
> device).

> ✅ **Proven end-to-end on hardware 2026-08-02** — the reference Q was taken
> `nexusqd` r10 / `nexusq-control` r16 → r11 / r19 entirely from the app's *Nexus Q*
> Settings section. Record: `../docs/2026-08-02-device-ota-and-wifi-nogw-heal.md`.

### 12.1 Trust model — the signed apk repo (no new key)

A signed **apk repository on GitHub Pages** hosts the device packages:
`https://petronijus.github.io/nexusQ-reloaded/nexusq` (the `gh-pages` branch,
republished by `scripts/publish-ota-repo.sh` — which `scripts/package-release.sh`
now runs itself, so cutting a release publishes both tracks and then gates on them
agreeing; `pmos/ota-packages.list` is the published set, 2026-08-30). The device **already
trusts the `pmos@local` build key** (baked in `/etc/apk/keys` at image build), which
signs every one of our packages — so `apk` installs them straight from the repo with
**no new key and no reflash**. `nexusq-control` adds the repo to
`/etc/apk/repositories` idempotently on first check.

**Scope:** what the OTA repo ships is listed in
[`../pmos/ota-packages.list`](../pmos/ota-packages.list), from our daemons and the
device config to the players and the GPU stack. **Flash-only (never OTA'd):**
`nexusq-glibc-rt`, the ~180 MB glibc-rt Roon base, split out of the device package
because it is over GitHub's 100 MB limit (`publish-ota-repo.sh` refuses any apk
≥ 99 MB). `linux-google-steelhead` is published only as the **payload source** of
`nexusq-kernel-ota`, which applies a kernel from the trial slot; `apk` never
installs it (§12b). ⚠️ A pre-split device must be **reflashed once** to adopt the
split (it can't OTA config r62 without the flash-only glibc-rt dep); afterward the
config is incremental.

### 12a.1 Methods — App update (daemons)

| Method | Params | Result |
|---|---|---|
| `checkNexusUpdate` | — | `{ packages: [{ name, installed, available, upgradable }], updateAvailable: bool, repo }` — `apk update` + `list --upgradable`/`--installed`; installs nothing |
| `installNexusUpdate` | `{ async?: bool }` | With `async: true` (control r70+): `{ started: true, job }` at once — a **`daemons` job** (§12d) upgrades the daemons, narrates on the ring and restarts the changed ones (incl. this bridge). Without it, the blocking form: waits for that job and answers `{ ok: true, upgraded: [name], restarting: bool, triggerErrors: [name], output }`. `triggerErrors` (control r67): packages whose apk trigger failed in a transaction that still committed, tolerated only for triggers inert on the Q (`postmarketos-mkinitfs`); the update counts as done (see `installSystemUpdate`). Older daemons omit it; treat absent as `[]`. |

Only one install runs at a time: while a job runs (§12d), another install is
refused with error **`busy`** ("an update is already installing") rather than racing a
second `apk upgrade`, and both checks answer `{ busy: true, … }` at once. (A flaky link had the app resend the call; with per-request
threads that launched a second upgrade over the first, and the first got killed =
`Terminated` when control restarted itself.) Other errors: `unavailable`
(`apk upgrade` failed / cannot edit `/etc/apk/repositories`), `timeout` (apk did not
respond).

> **The install DROPS the app link — that is EXPECTED, not a failure.** The upgrade
> restarts `nexusq-control` itself (last, via `systemctl --no-block`), so the TCP
> connection closes mid-call. The client confirms success by **reconnecting and
> re-checking the version** (`checkNexusUpdate` with no pending update == success),
> never by treating the disconnect as an error.

### 12.3 LED narration (→ nexusqd `progress` / `mblink`, see §4/§6)

An update that merely **waits** is signalled **only on the dedicated mute LED** — the
ring stays on the user's colour theme. The mute LED "software update available" blink
is a **persistent** indicator (it survives a theme change or the music visualiser),
suppressed only while the mute LED is doing its real job (an actual mute or a volume
overlay) and resuming the moment that ends.

| Phase | LED |
|---|---|
| Update available | mute LED **blinks amber** — `mblink 255 140 0` — while a daemon update (`checkNexusUpdate`) **or** a release (§12c) is pending; `mblink stop` when neither is (control r64+; before, only `checkNexusUpdate` drove it). The bridge re-asserts it on the ring's 30 s beat, so a restarted nexusqd gets it back; nexusqd r26+ treats a repeat as a no-op |
| Preparing (refreshing the package lists) | mute-LED blink held dark for the whole job; the ring spins (`spin 0 153 204 2`) |
| Downloading (control r70+, either track) | the ring **fills with the download's real progress** in deep blue — `progress <pct> 0 70 160`, 0–100 % of the download |
| Installing | the ring **fills again** with the install's real progress in bright cyan — `progress <pct> 0 200 255` |
| Applying (restarts) | the ring spins |
| Success | ring flashes **green** (`set 0 255 0`), held ~2.5 s, then back to the theme (or stays green into a reboot) |
| Failure | ring flashes **red** (`set 255 0 0`) ~2.5 s, then back to the theme; once the job has ended the bridge compares the release with what is installed again, and the mute LED blinks again if something is still pending |

The job (§12d) drives the ring itself, so the narration goes on while the bridge
restarts. Before r70 the daemon track eased a `progress` bar toward a soft cap
and the system track spun for the whole install.

These use two nexusqd LED primitives (r11), also listed in the §4 LED-ring table:
- **`progress <pct> [R G B]`** — a determinate ring bar: lights `pct`% of the 32-LED
  ring in the colour (default `#0099CC`), the rest a dim track. A manual mode, cleared
  by `set` / `off` / `breathe` / `spin` / `auto`.
- **`mblink R G B | mblink stop`** — an autonomous blink of the **mute LED** in the
  given colour; the daemon owns the on/off cadence. `mblink stop` clears it and
  restores the mute LED to the current muted state.

### 12b. System — the whole-appliance "apt upgrade" (`nexusq-control` r21+)

The **System** track upgrades **every** upgradable package (base musl/systemd/python
from the Alpine·pmOS mirrors + our config + daemons from the OTA repo) — the
"apt upgrade" of the appliance — **except the kernel**.

| Method | Params | Result |
|---|---|---|
| `checkSystemUpdate` | — | `{ packages: [{ name, installed, available }], updateAvailable: bool, kernel, repo }` — `apk update` + `apk version -l '<'`, **minus the kernel**; `kernel` is the running `uname -r` (read-only). Installs nothing. Does **NOT** blink the mute LED (that stays the §12a "daemon available" indicator). |
| `installSystemUpdate` | `{ async?: bool }` | With `async: true` (control r70+): `{ started: true, job }` at once — a **`system` job** (§12d). Without it, the blocking form waits for that job and answers `{ ok: true, changed: [name], daemons: [name], rebootRecommended: bool, systemdChanged: bool, output }` — `apk upgrade --available` across the system **except the kernel**; restarts changed daemons, **reboots if base libc/init churned**. `systemdChanged` (r36, 2026-09-05) is true when `systemd` or a `systemd-*` package was in `changed` (not `postmarketos-base-systemd` / `linux-pam-systemd` / `nftables-systemd`); the daemon then runs `systemctl daemon-reexec` **before** any restart — a freshly installed systemd left the old PID 1 unable to exec services (`status=127`, no output) until re-exec. Otherwise a `daemon-reload` precedes the restarts. Older daemons omit the field; treat absent as `false`. `triggerErrors` (r67): the packages whose inert trigger (only `postmarketos-mkinitfs`) failed after the transaction committed -- apk then exits non-zero with "N error(s)" although everything is installed (postmarketos-mkinitfs 2.12.0-r1, 2026-10-12, ran a binary its own package had moved). Only such trigger failures are tolerated; a failed trigger of any other package (our device package pins the amplifier gain in its trigger), any other `ERROR:` line, or a non-zero exit without one, is still `unavailable`. Since r68 the daemon also accounts for the error apk *remembers*: after a failed trigger the package stays flagged and every later transaction, even one that runs no trigger, ends "1 error" with exit 1 and no `ERROR:` line; the daemon asks `apk fix --simulate` which packages are flagged and tolerates the count only when the inert trigger lines plus the flagged inert packages explain it (any other flagged package, or a count they do not explain, is `unavailable`). Treat absent as `[]`. |

**This track never applies a kernel.** Applying one is a boot-partition write, which
since 2026-08-18 has its own path — `nexusq-kernel-ota`'s health-gated trial slot
(kernel-OTA Phase 2), with fastboot / fastboot-over-ssh as bootstrap and rescue.
`checkSystemUpdate` skips `linux-google-steelhead`; `installSystemUpdate` runs
`--available` **with `--ignore linux-google-steelhead`** — the OTA repo *does* carry
that apk (as the trial-slot updater's payload source since 2026-08-23), so "the
mirrors never offer a newer kernel" is no longer what protects this path.

**Reboot contract.** `rebootRecommended` (and the actual `systemctl reboot`) fire when
any changed package name starts with **`musl` / `systemd` / `kmod` / `eudev` /
`busybox` / `openrc`** — base libc/init that only fully takes effect after a reboot.
On reboot the ring stays **green** (last thing seen = success); the app reconnects when
the Q is back. Otherwise the theme is restored and only changed daemons restart.

**LED: the real progress (r70+).** The job narrates the download and the install on
the ring as described in §12.3. (Before r70 the system install only spun: apk gave no
percentage that the bridge could read.) One install at a time (`Err "busy"`); the
install can drop the app link (bridge restart / reboot) — that is **expected**; a client
reconnects and reads the job (`getUpdateJob`, §12d).

### 12c. Release watch — "a new release is out" (`nexusq-control` r64+)

The Q learns about a new **release** on its own, so the app can tell its owner
without being opened (Petr, 2026-09-30). Only **our releases** count: the
Alpine/pmOS base packages change almost daily on edge and install with the next
update, but never announce themselves. The phone app is not part of this; it
updates through its store.

**What a release is.** Every publish of the OTA repo writes
`<repo>/release.json` (`scripts/release_manifest.py`): the hand-written notes of
`pmos/release-notes.json` plus the version of each of our packages the signed
index carries (the kernel payload excluded).

```json
{ "schema": 1, "version": "2.0.0", "date": "2026-10-01",
  "headline": "Quieter, a smarter ring, one volume, and it tells you what's new",
  "items": [ { "icon": "power", "title": "Quiet when idle",
               "text": "The Q sleeps deeper when nothing plays, …" } ],
  "packages": { "nexusqd": "0.1.0-r26", "nexusq-control": "0.1.0-r64", … } }
```

Limits: `headline` ≤ 80 characters, 1–5 `items`, `title` ≤ 40, `text` ≤ 140.
`icon` is one of `new` `sound` `speaker` `wifi` `bluetooth` `power` `lights`
`music` `usb` `fix` `security`; the device shows any other as `new`.

A release is **pending** on a unit when one of its packages is installed there at
a lower version (`apk version -t`), and **current** when none is. A package the
release lists but the unit does not have is not pending: an upgrade would not
install it.

**When.** 3 minutes after the bridge starts, then every **6 hours** (30 minutes
after a failed check). A check is one HTTPS GET with the last ETag (an unchanged
manifest answers 304 with no body) and `apk info -v`; no `apk update`. The state
is kept in `/var/lib/nexusq/release-status.json`, so after a restart or a reboot
the answer is there at once, without the network. After every install, and at
every start, the release is compared with what is installed again.

| Method | Params | Result |
|---|---|---|
| `getUpdateStatus` | `{ refresh?: bool }` | status object (below). `refresh: true` checks now (network, up to ~20 s) instead of answering from the last check. |

Event: **`updateStatusChanged`** (the status object), pushed when the pending or
the current release or the error changes; a check that finds the same answer
pushes nothing.

```json
{ "id": "nexusq_f88fca2048e1", "checkedAt": 1790086400,
  "available": { "version": "2.0.0", "date": "2026-10-01", "headline": "…", "items": [ … ] },
  "current": null,
  "error": null }
```

- `available`: the published release while it is pending here, else `null`.
- `current`: the published release once this unit runs it (so a client can show
  "what's new" after the update), else `null`. Both `null` = no release known.
- `error`: why the last check did not count (no network, a malformed manifest),
  else `null`. The last good release stays in force.
- `checkedAt`: epoch seconds of the last successful check, `null` before one.
- Installing a pending release is the System track's `installSystemUpdate`
  (§12b), which carries our packages with it.

- `id`: the answering unit's `getDeviceInfo` id, so a client that remembers
  several Qs files the answer under the right one (and drops an answer from a
  Q that took over a remembered address).
- A `refresh` within 60 s of the last check answers from that check, and two
  checks never run at once: a LAN client cannot drive fetches.
- GitHub Pages caches `release.json` and the APKINDEX separately (about 10
  min): right after a publish, an install can find nothing new while the
  release already reads as pending. It settles by itself at the next check.

Errors: `bad_request` (`refresh` not a bool).

**Mute LED.** The amber "update available" blink (§12.3) now has two reasons, a
pending release and a pending daemon update (`checkNexusUpdate`); it blinks while
either holds and is held dark while an install runs.

**Draft notes.** `pmos/release-notes.json` carries `"draft": true` until the
release is approved; a publish meanwhile (a hotfix) keeps the release.json
already on gh-pages, and `package-release.sh` refuses a draft.

**Publishing rule.** `publish-ota-repo.sh` refuses to publish a manifest with the
version already on gh-pages but other packages: a unit that installed that
release would read it as pending again, with notes it has seen. A change of
packages is a new version with its own notes. `package-release.sh` refuses a
release whose `pmos/release-notes.json` is for another version.

### 12d. Install jobs — progress, and an install that cannot be killed (`nexusq-control` r70+)

An install is a **job** (docs/2026-11-15-ota-jobs.md): `installSystemUpdate` /
`installNexusUpdate` with `async: true` start it and answer at once. The job runs
in its own unit (`nexusq-ota@system` / `nexusq-ota@daemons`), not in the bridge, so a
bridge restart (its own upgrade) does not stop it. A separate apk process downloads
the packages the update needs first, with nothing changed on the system, then another
installs from that download; the download can be stopped and resumed, the install is never signalled
(a shutdown waits for it). A job that a power cut or
a reboot interrupted is started again by the bridge at its next start and finishes
from what was downloaded (at most three attempts).

| Method | Params | Result |
|---|---|---|
| `getUpdateJob` | — | `{ job }` — the current job, or the last one once it ended; `job: null` when this unit never ran one |

Events, to every client:

- **`updateProgress`** (the job object) while a job runs, when something a person
  would notice changed (phase, percent, package, stalled, the ETA in 10 s steps), at
  most about twice a second; also once right after a start.
- **`updateFinished`** (the job object) once, when it ends — also when it ended while
  no bridge watched (it restarted this bridge, or the Q rebooted), told by the next
  bridge as it starts.

The **job object**:

```json
{ "id": "20261115-101500-system", "kind": "system",
  "state": "running", "phase": "installing",
  "attempt": 1, "resumed": false,
  "startedAt": 1794736500, "updatedAt": 1794736722, "finishedAt": null,
  "stalled": false,
  "progress": { "percent": 71, "phasePercent": 32,
                "packagesDone": 125, "packagesTotal": 393,
                "current": "pulseaudio",
                "bytesDone": null, "bytesTotal": null, "etaS": 250 },
  "result": null, "error": null }
```

- `kind`: `system` (§12b) or `daemons` (§12a).
- `state`: `running`, then `done` or `failed`.
- `phase`: `preparing` (refreshing the package lists) → `downloading` → `installing`
  → `applying` (restarts) → `rebooting` (base libc/init changed; the job is `done`
  when the Q is back) → `done` | `failed`. A phase with nothing to do is skipped.
- `progress.percent`: overall, 0–100, never goes back (preparing 0–5, downloading
  5–60, installing 60–95, applying 95–100). `phasePercent`: of the current phase,
  from apk's own progress (bytes). `packagesDone`/`packagesTotal` and `current`: the
  package apk is at in this phase. `bytesDone`/`bytesTotal`: the download only,
  else `null`. `etaS`: seconds left, an estimate (while downloading it includes the
  install, at about a second a package); `null` until it can be told.
- `stalled`: the install has made no progress for 10 minutes. It goes on (apk is
  never killed while it installs); a client says so. A download that makes no
  progress for 5 minutes is stopped instead and the job fails — nothing was changed,
  and a new install resumes from what came.
- `resumed`, `attempt`: the job is finishing an interrupted one. The `result` of a
  resumed job lists only what that attempt installed.
- `result` (when `done`): the fields of the blocking answers above — `changed`,
  `daemons`, `rebootRecommended`, `systemdChanged`, `triggerErrors`, `output`, and
  for `daemons` also `upgraded`, `restarting`.
- `error` (when `failed`): why, in words a person can read ("not enough space: the
  update needs about 900 MiB free, the Q has 610 MiB"). Room is checked before the
  download: the download, plus what apk says the system grows by, plus 192 MiB.

Errors of the install methods: `busy` (a job runs), `bad_request` (`async` not a
bool), `unavailable` (the job could not start; and in the blocking form, the job's
`error`).

## 13. MQTT telemetry provisioning — v1.12.x

The Q publishes health telemetry over the home MQTT broker (`nexusq-mqtt`
daemon → `nexusq/health/state` + Home Assistant discovery). The broker
credentials are a **per-home secret**: they are never baked into the (public)
image, and the appliance has no input surface of its own — so **the companion
app is the only provisioner**. The app's "Connect to MQTT" dialog saves the
credentials for its own subscription AND hands the same values to the device
here. The device stores them in `/etc/nexusq/mqtt.json` (0600, root-only);
`nexusq-mqtt` has `ConditionPathExists` on that file and is restarted by the
provision call, which is what arms it the first time.

### 13.1 `getMqttStatus`

→ `{}`
← `{"configured": bool, "host": str, "port": int, "username": str,
    "prefix": str, "active": "active"|"inactive"|"unknown"}`

The **password is never returned** — by any verb, ever. `active` is the
`nexusq-mqtt.service` unit state (a truthful "is the device publishing").

### 13.2 `setMqttConfig`

→ `{"host": str, "username"?: str, "password"?: str,
    "port"?: int (1..65535, default 1883), "prefix"?: str (default "nexusq"),
    "interval_s"?: int (10..600, dropped when out of range)}`
← the same shape as `getMqttStatus` (password-less), after the restart.

The credentials are optional (since `nexusq-control` r74 and `nexusq-mqtt` r19, GitHub issue #7): a broker
that allows anonymous clients needs neither. An absent, `null` or empty
`username`/`password` means none, and the device's CONNECT then carries no
credential flag at all; `getMqttStatus` reports `"username": ""`. A password
without a username is refused, as MQTT 3.1.1 refuses it. A call **without a
`password` key** for the same username as stored **keeps the stored
password**: it is never returned, so a client that only edits the host or the
prefix cannot resend it. An explicit `"password": ""` or `null` clears it. An older device
answers `bad_request` to a call without credentials.

Errors: `bad_request` (missing/empty host; a password without a username; a
non-string credential; bad port type/range), `unavailable` (config not writable), `timeout` (restart hung).
The write is atomic (0600 tempfile + rename — never world-readable, even
transiently); host/username are trimmed, the **password is taken verbatim**
(trailing whitespace could be legitimate). The password is never logged.

Event: `mqttStatusChanged` (the password-less status) is pushed to every
subscribed client so their MQTT panels reconcile.

Security note (accepted trade-off, Petr's call 2026-08-10): the credentials
transit the **unauthenticated plaintext LAN TCP 45015** control link — the
same trust level as every other verb (anyone on the LAN can already control
the device). The alternative (a dedicated low-privilege broker user for the
device) was rejected in favour of one household broker login.

## 14. Hardware EQ (TAS5713 biquads) — 7-band parametric, kernel r50+

GitHub issue #2 asked for an EQ ("the bass is horrible" on a donor speaker).
It is implemented **in the amplifier's own DSP**, not in software: the TAS5713's
main EQ bank is **7 biquads per channel**, exposed by our kernel as ALSA
integer-array controls (`CH1/CH2 - Biquad 0..6`). All seven are used, written
identically to both channels (stereo-linked).

Filtering is post-mix in the amp die: one EQ covers Spotify/AirPlay/Roon/USB
alike, **zero CPU, zero added latency** (measured 2026-08-24: PulseAudio 22.24 %
flat vs 22.11 % at bass+6/treble+6 — the biquad is in the path either way), and
the digital chain before the amp stays bit-exact. Coefficients are RBJ, computed
for the chain's pinned 48 kHz and packed as 3.23 fixed point (TI convention:
a1/a2 negated). The device persists state in `/etc/nexusq/eq.json` and re-applies
it at every `nexusq-control` start (the DAP powers up flat).

⚠️ **Kernel r50 or newer is required.** r49 exposes the controls — so
`supported` is `true` — but its write path is broken by an upstream 32-bit bug
that loads `0xFFFFFFFF` into the amp whatever you ask for. That is **not**
detectable from this API; see `docs/2026-08-24-eq-biquad-write-broken.md`.

### 14.1 Band model

```json
{"type": "peaking", "freq_hz": 900.0, "gain_db": -3.5, "q": 1.4, "enabled": true}
```

| field | values |
|---|---|
| `type` | `lowshelf` · `peaking` · `highshelf` |
| `freq_hz` | 20 … 20000 |
| `gain_db` | −12 … +12 (`0`, or `enabled:false`, writes exact unity — not a computed 0 dB filter) |
| `q` | 0.3 … 8 — the **Q** of a peaking band; for a shelf it is RBJ's **S (slope)**, 1.0 being the maximally flat shelf |
| `enabled` | bool |

Defaults, chosen so a device upgraded from the two-knob version sounds
identical (bands 0 and 6 keep the old 100 Hz / 8 kHz shelves):

| band | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| type | lowshelf | peaking | peaking | peaking | peaking | peaking | highshelf |
| Hz | 100 | 200 | 430 | 900 | 1800 | 3800 | 8000 |

Out-of-range numbers are **clamped**, not rejected; an unparseable band falls
back to its default rather than failing the request — a corrupt stored file must
never stop the daemon starting. What *is* refused outright, before any I2C
write, is an **unstable filter** or a coefficient that will not fit 3.23: on a
25 W amp a wrapped coefficient is worse than a declined filter, which is exactly
what the 32-bit `max` bug produced.

### 14.2 Preamp and headroom

Seven bands can stack past +12 dB and clip. `preamp_db` (−24 … 0) attenuates the
whole chain; it is folded into **band 0's feed-forward coefficients**, because
the amp's only gains (`Master Volume`, `Speaker Volume`) are the **user's
volume** and must never be hijacked for headroom.

`headroom_db` is the peak of the summed response over a 1/12-octave grid,
20 Hz–20 kHz, *including* `preamp_db`. Positive means the chain can clip.
Sending `auto_preamp: true` sets `preamp_db` to exactly cancel that peak.

### 14.3 `getEq`

→ `{}`

←

```json
{"supported": true, "bands": [...7...], "preamp_db": 0.0, "headroom_db": 0.0,
 "max_bands": 7, "limits": {...}, "bass_db": 0.0, "treble_db": 0.0}
```

`supported=false` means a kernel without the biquad controls — show the EQ
disabled. **`bass_db`/`treble_db` are still returned**, derived from the first
`lowshelf` and last `highshelf` band, so the shipped **1.14.0** app (which knows
only those two fields) keeps working against a newer daemon.

### 14.4 `setEq`

→ `{"bands"?: [...], "preamp_db"?: number, "auto_preamp"?: bool,
    "bass_db"?: number, "treble_db"?: number}`

← the same shape as `getEq`, after the hardware write.

Either shape is accepted. `bass_db`/`treble_db` set the gain of the shelf bands
and **leave the other five alone**, so an old client cannot silently wipe a
parametric curve. A short `bands` array leaves the remaining bands unchanged.
Emits `eqChanged` with the applied state.

Errors: `bad_params` (wrong type, or more than `max_bands` bands),
`unavailable` (kernel without the controls, a failed `amixer` write, or an
unwritable config file). **Hardware first, persist second** — a failed write
leaves the stored file matching what the chip actually runs.

### 14.5 `listEqPresets`

→ `{}`

← `{"presets": [{"id": "loudness", "label": "Loudness", "bands": [...], "preamp_db": -5.0, "builtin": true}]}`

Presets live on the device so every client sees the same ones. Applying one is
just a `setEq` with its `bands` and `preamp_db` — one write path, not two. Each
ships with enough preamp not to clip.

Built-ins come first and carry `"builtin": true`; the user's own saved presets
follow with `"builtin": false`. Only the latter may be deleted — a client should
offer delete on exactly the presets that flag marks.

An older daemon omits `builtin` entirely; read a missing field as `true` (all
built-in) and hide save/delete, since it has nowhere to put them.

### 14.6 `saveEqPreset`

→ `{"name": "Vinyl"}` — snapshots whatever the amplifier is running right now

→ `{"name": "Vinyl", "bands": [...], "preamp_db": -3.0}` — saves an explicit curve

← the full `listEqPresets` reply, plus `"id"` of the preset just written

Saved on the Q, in `/etc/nexusq/eq-presets.json` — a file of its own, separate
from the live `eq.json`, so a mangled preset list can only ever lose presets and
never the EQ. The presets belong to the speaker: they survive reinstalling the
app and every client sees them.

The id is derived from the name, so **saving an existing name replaces it** —
"Vinyl" saved twice is one preset, not two. Names are trimmed, at most 24
characters, and must contain at least one letter or digit. At most 24 saved
presets; replacing one still works at the cap.

Bands are clamped through the same validator as `setEq`, on the way in *and* on
the way out, so a hand-edited file can never hand the amplifier a coefficient
`setEq` would have refused.

Errors: `bad_params` (missing/blank/oversized name, a name with no alphanumeric
character, more than `max_bands` bands, or the cap reached), `unavailable`
(unwritable config file). Emits `eqPresetsChanged`.

### 14.7 `deleteEqPreset`

→ `{"id": "u:vinyl"}`

← the full `listEqPresets` reply

Errors: `bad_params` (no such saved preset, or an id that is not a saved one —
built-ins are refused explicitly), `unavailable` (unwritable config file). Emits
`eqPresetsChanged`.

---

## 15. Rename over the LAN link — `setName` (nexusq-control r34+)

Until r34 a device could only be renamed through **§8**, i.e. over a bonded
Bluetooth RFCOMM link, because `setName` lived in `nexusq-setupd`. That made an
ordinary settings change depend on the pairing state — and with two Nexus Qs on
one phone it could be unreachable entirely. `nexusq-control` now serves the same
verb over the normal TCP link.

```jsonc
→ {"id":9,"method":"setName","params":{"name":"Šumperák","room":"cottage"}}
← {"id":9,"result":{"name":"Šumperák","room":"cottage",
                    "hostname":"sumperak","mdns":"sumperak.local"}}
```

`room` is **optional and defaults to the current room**, not to empty: a rename
that omits it must not silently clear it.

What it changes, all together:
- the system **hostname** (`hostnamectl`), via the same `sanitize_hostname` rule
  as setupd — ascii-fold, lowercase, non-alnum runs → `-`, ≤63 chars, fallback
  `nexusq`. The two implementations are deliberately identical and pinned by
  tests on both sides; **change one, change the other**;
- `/etc/nexusq/device.json`, written atomically — since device r103 (2026-09-19)
  a symlink into the persist store, written *through* (`write_identity()` in
  nexusq-control r46 / nexusq-setupd r5), so the name survives a reflash;
- the **mDNS advertisement** (§2), re-published under the new name.

⚠️ **It does NOT restart nexusq-control**, which is the one thing it does
differently from setupd's version. setupd can restart the bridge — it is a
different process. This one *is* the bridge, and the reply still has to travel
over the connection, so it re-advertises in-process instead. The practical
effect is better: the app keeps its link through a rename and has no reconnect
to wait out. The **mDNS name does change**, so a *later* launch discovers the
device under the new name.

librespot is restarted best-effort (it reads the Spotify Connect device name
once, at start). Spotify being switched off must never turn a successful rename
into an error — by then the name is already on disk.

Emits `deviceInfoChanged` `{name, room}` to every subscriber, so a second phone
does not keep showing the old name.

Errors: `bad_request` (missing/blank/non-string name, non-string room),
`internal` (hostname change or identity write failed — validated before any side
effect, so a refusal leaves no half-rename behind), `unavailable`
(`hostnamectl` unreachable).

## 16. Diagnostics mode — verbose device logs for a limited time (nexusq-control r51+)

A fault seen in the field often needs a debug log that nobody wants running
all the time: librespot at `debug` logs every Spotify Connect frame into the
eMMC journal. This mode switches the streaming services to verbose logging
for a set number of hours and **switches itself off** when they run out. The
app offers it in the Developer screen; it is separate from the app's own
debug log.

| method | params | result | event |
|---|---|---|---|
| `getDiagnostics` | — | diagnostics object (below) | — |
| `setDiagnostics` | `{ enabled: bool, hours?: number }` | diagnostics object | `diagnosticsChanged` (the same object) |

`hours` defaults to **24**; the range is `(0, maxHours]` with `maxHours` = 72.
Switching it on while it is on restarts the count **from now**. Switching it
off ends it at once.

```jsonc
{
  "enabled": true,
  "until": 1790086400,        // epoch s (wall clock), null when off
  "remainingS": 86312,        // 0 when off
  "endedAt": null,            // epoch s the last session ended, while off
  "maxHours": 72,
  "services": [
    {"id": "spotify", "name": "Spotify Connect", "running": true,  "verbose": true},
    {"id": "airplay", "name": "AirPlay",         "running": false, "verbose": false}
  ],
  "pending": []               // running services still in the other mode
}
```

What verbose means per service: librespot `RUST_LOG=libmdns=info,librespot=debug`,
shairport-sync `-vv`. The launchers read the mode when a service starts
(`nq-diag active`, state in `/var/lib/nexusq/diagnostics.json`).

**A running service is restarted into the new mode only when it is not
playing** — not playing and not holding a paused track (`nowPlaying.source`
is not that service). Until then it is listed in `pending`, and the app should
say the change applies when playback stops. The bridge re-checks every 30 s
while anything is pending and pushes `diagnosticsChanged` once it is applied;
the expiry is pushed the same way. A service that is not running needs
nothing: it starts in the right mode.

`running`/`verbose` are read from the process itself (its environment carries
`NEXUSQ_DIAG=1` when verbose), not remembered, so they are right after a bridge
restart or a reboot. While a launcher is still starting (it waits for a WiFi
address) the service reads `running: true, verbose: false` and is not pending.

The end time is wall clock. The RTC does not keep time, but `timesyncd`
restores the last saved time at boot, so after a power cut the mode runs at
most as much longer as the unit was off.

Errors: `bad_request` (`enabled` not a bool, `hours` outside the range or not
a number), `internal` (the state file could not be written; nothing changed).

Home Assistant sees the mode as the diagnostic binary sensor **Diagnostics
mode** (nexusq-mqtt r8).

## 17. Local setup — the wizard on the Q itself (nexusq-control r74+)

`nexusq-setup` (GitHub issue #10) sets the Q up from its own HDMI screen and a
keyboard (the console on tty1, or a GTK window on the HDMI desktop) or from any
terminal. It runs as whoever sits at the keyboard, so it is a client of this
bridge, like the app. These methods are its privileged half. They are served to
**loopback clients only** (`127.0.0.0/8`, `::1`). Anyone else gets `forbidden`:
a phone has the Bluetooth setup (§8) for this, and nothing on the LAN may
change the Q's Wi-Fi.

The Wi-Fi methods are `nexusq-setupd`'s own `SetupCore`, loaded from
`/usr/bin/nexusq-setupd`. So they take the same parameters and return the
same errors as their §8.3 namesakes: `wrong_password`, `not_found`,
`timeout`, `bad_request`, `unavailable`. Everything else the wizard sets goes
through the ordinary methods: `setName`, `setTheme`, `setOutput`,
`setVolume`, `setMqttConfig`.

| Method | params | result |
|---|---|---|
| `getSetupState` | — | `{ done, via, at, wifiProvisioned, network }` |
| `scanNetworks` | — | `{ networks: [ {ssid, signal, security} ] }` (§8.3) |
| `setWifi` | `{ ssid, psk?, security?, hidden? }` | §8.3; may take 90 s |
| `getNetworkState` | — | `{ state: "idle"\|"associating"\|"online", ip?, ethernet: bool }` |
| `finishSetup` | `{ via: "console"\|"desktop"\|"terminal" }` | `{ done: true, via, at }`; event `setupStateChanged` |

**The setup-done marker** is `/etc/nexusq/setup.json`, a symlink into the
persist store (device r135), so a flash keeps it. Its content is
`{"done": true, "via": "app"|"console"|"desktop"|"terminal"|"migrated",
"at": "<ISO 8601>"}`. A Q is **fresh** until a setup has finished anywhere:

- `nexusq-setupd`'s `finishSetup` writes `via: "app"`.
- This `finishSetup` writes the local paths.
- `getSetupState` records a Q that the app set up before the marker existed
  as `migrated`. Such a Q has a Wi-Fi profile, and the app's setup cannot
  finish without one.

A missing or unreadable marker reads as fresh. The worst that does is show the
first-run wizard once more.

Unlike §8.3, a local `finishSetup` does **not** need Wi-Fi: a Q set up on its
console may live on Ethernet. The ring breathes green, then returns to the
user's theme.

A local setup that finishes while a Bluetooth setup window is open closes
that window within 15 s. A "migrated" marker does not count: it can appear
between the app's own `setWifi` and `finishSetup`.

At boot, `nexusq-setup-needed` opens no window for a set-up Q that has a
Wi-Fi profile **or an Ethernet cable with carrier**. Without the Ethernet
rule, an Ethernet-only Q would stay discoverable and pairable for good. A
set-up Q with neither still gets its window, because that is its only way back
onto the network: the marker survives a flash, and `startSetupMode` needs the
network.

`setWifi` (both paths, setupd r9) joins under a staging profile and replaces
the old one only once the new one is up, so a wrong password keeps the old
network. A `startSetupMode` re-provision still works on a set-up Q.

## 18. Network — Wi-Fi and Bluetooth switches (nexusq-control r80+, app 1.29.0)

Settings → Network: switch the Q's Wi-Fi off while it is on a cable, and its
Bluetooth off when nothing pairs with it. Home Assistant gets the same two
switches (nexusq-mqtt r20, `switch.<node>_wifi` / `_bluetooth`, entity
category `config`) through the same methods.

| Method | Params | Result |
|---|---|---|
| `getNetwork` | — | the snapshot below |
| `setWifiEnabled` | `{enabled: bool}` | the snapshot; `conflict` when `false` and the cable does not carry the home network |
| `setBluetoothEnabled` | `{enabled: bool}` | the snapshot; `unavailable` when the adapter is not up |

Event `networkChanged` carries the snapshot after every switch, and whenever
the Q changes a radio by itself (below).

```json
{"wifi": {"enabled": true, "wanted": false, "fallback": true, "connected": true,
          "ssid": "Home", "signal": 71, "ip": "192.168.20.246"},
 "ethernet": {"link": false, "ip": null, "lan": false},
 "bluetooth": {"enabled": true, "wanted": true, "available": true}}
```

- `wanted` is the user's switch, kept in `/etc/nexusq/radios.json` (in the
  persist store since device r139, so it survives a flash). `enabled` is what
  the radio is doing.
- `ethernet.lan`: link up **and** the default route through `eth0`. An
  eth-direct cable to one PC has no default route, so it never counts.
- `getNetwork` runs `nmcli` and `busctl` on the Q: it is not in `getState`,
  and the app asks once per connection and then follows `networkChanged`.

Rules the bridge enforces (the app only explains them):

- **Wi-Fi off needs the cable.** Without `ethernet.lan` the request is
  refused with `conflict`, because the Q would be unreachable. The radio goes
  off about a second after the reply, which may travel over that Wi-Fi. A
  `setWifiEnabled(true)` within that second cancels it.
- **Wi-Fi comes back by itself.** When the cable has not carried the home
  network for 180 s, the Q turns Wi-Fi on again and reports `fallback: true`.
  The wish stays off. Once the cable has been back for 60 s, Wi-Fi goes off
  again.
- **The wish holds both ways.** A Wi-Fi switched off behind the bridge's back
  (`nmcli` over ssh) is switched on again while the wish is on. The guard
  ticks every 30 s while a radio is wished off and every 5 min otherwise. A
  tick reads sysfs and `/proc` only: wlan0's IFF_UP flag follows
  NetworkManager's switch.
- **Every boot starts with Wi-Fi on.** NetworkManager would keep the switch
  in its state file across reboots, so device r139 resets it before
  NetworkManager starts. Only a running bridge that sees the cable on the home
  network takes Wi-Fi off again, so a bridge that does not start leaves it on.
- **Bluetooth off yields to a Bluetooth setup.** bluetoothd powers the adapter
  at every start; the bridge powers it off again when a new bluetoothd
  appears. While a setup is open (`nexusq-setupd` running, or
  `startSetupMode`'s force flag), the adapter stays on, and it goes off once
  the setup is over.
- The kernel has no rfkill. The switches are NetworkManager's Wi-Fi radio
  and bluez's `Adapter1.Powered`. The wish is written to disk before it
  counts: a failed write fails the request and changes nothing.

**The app follows the Q's addresses.** `getNetwork` gives the cable's and the
Wi-Fi's IP. The app's TCP client keeps both, and a failed dial moves on to
the next one. Before it sends `setWifiEnabled(false)`, the app opens a
connection to the cable's address. If this phone cannot reach it (another
VLAN, a guest network), the app sends nothing and says why (`unreachable`, an
app-side error). After a successful `setWifiEnabled(false)`, the next dial
goes to the cable's address. A cable that dies while Wi-Fi comes back is found
the same way.
