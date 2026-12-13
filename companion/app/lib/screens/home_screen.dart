import 'dart:async';
import 'package:flutter/material.dart';
import '../debug/app_log.dart';
import '../protocol/models.dart';
import '../spotify/transport_rules.dart';
import '../state/device_controller.dart';
import '../theme/nexusq_theme.dart';
import '../update/release.dart';
import '../update/release_alerts.dart';
import '../update/release_background.dart';
import '../update/update_coordinator.dart';
import '../spotify/spotify_player.dart';
import '../widgets/device_sphere.dart';
import '../widgets/eq_card.dart';
import '../widgets/lights_section.dart';
import '../widgets/whats_new.dart';
import 'connect_gate.dart';
import 'debug_log_screen.dart';
import 'devices_screen.dart';
import 'settings_screen.dart';

/// Faithful to the original Nexus Q app: the black "drop ball" sphere as the
/// device, over a Holo-dark settings list (volume, brightness, light theme),
/// plus a now-playing block (our addition, from librespot).
/// Colour for the device name under the sphere: the light theme's own colour,
/// so the name reads as a label for the ring it sits beneath and follows it
/// when the theme changes.
///
/// ⚠️ Not simply `theme.primary`. The **Off** theme is `0xFF000000`, and black
/// on this black canvas would erase the name — the one piece of text that says
/// which box you are looking at. Any theme too dark to read falls back to
/// white. Relative luminance, not a name check, so a future dark preset is
/// covered too.
Color nameColorFor(LedTheme theme) {
  final c = theme.primary;
  return c.computeLuminance() < 0.06 ? NexusQColors.white : c;
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.controller, this.releaseStore});
  final DeviceController controller;

  /// Where release alerts keep what they told the owner; the platform
  /// preferences unless a test hands in its own.
  final KeyValueStore? releaseStore;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  @override
  void initState() {
    super.initState();
    _noticeSub = widget.controller.notices.listen((msg) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
    });
    _updates.addListener(_onRelease);
    widget.controller.addListener(_onRelease);
  }

  UpdateCoordinator get _updates =>
      UpdateCoordinator.forClient(widget.controller.client);

  late final ReleaseAlerts _alerts = ReleaseAlerts(
    widget.releaseStore ?? SharedPrefsStore(),
  );

  /// The release answer last acted on, so a rebuild does not act twice.
  String? _releaseKey;

  /// A release answer arrived (or the Q's identity did, which it needs):
  /// note a pending release as seen here, so the background check does not
  /// ring for what the owner is looking at, and show "what's new" once when
  /// the Q now runs a release it was seen waiting for.
  Future<void> _onRelease() async {
    final status = _updates.release;
    final id = widget.controller.state.deviceId;
    if (status == null || id == null) return;
    final key = '$id|${status.available?.version}|${status.current?.version}';
    if (key == _releaseKey) return;
    _releaseKey = key;
    final name = widget.controller.state.deviceName;
    try {
      await _alerts.observe(
        KnownDevice(id: id, name: name, host: '', port: 0),
        status,
      );
      final shown = await _alerts.whatsNewToShow(id, status);
      if (shown == null || !mounted) return;
      await showWhatsNewSheet(
        context,
        deviceName: name,
        release: shown,
        installed: true,
      );
    } catch (e) {
      AppLog.add('update', 'release alerts: $e', warn: true);
    }
  }

  void _openRelease(BuildContext context, Release release) {
    final controller = widget.controller;
    showWhatsNewSheet(
      context,
      deviceName: controller.state.deviceName,
      release: release,
      installed: false,
      onUpdate: () {
        unawaited(_updates.installSystemUpdate());
        // Settings narrates the install; the home screen's indicator leads
        // back there too.
        Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) => SettingsScreen(
              client: controller.client,
              controller: controller,
            ),
          ),
        );
      },
    );
  }

  StreamSubscription<String>? _noticeSub;

  Future<void> _connectSpotify(
    BuildContext context,
    DeviceController controller,
  ) async {
    try {
      await controller.spotify.beginLogin();
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('$e'.replaceFirst('SpotifyAuthException: ', '')),
        ),
      );
    }
  }

  /// Which EQ band currently owns gestures, or null.
  ///
  /// While armed, the curve claims the gesture at pointer-down — but only
  /// inside the plot, so the list stays fully scrollable everywhere else and a
  /// drag that starts outside scrolls immediately rather than needing a tap to
  /// disarm first. A touch outside also disarms, via the Listener below.
  final ValueNotifier<int?> _eqArmed = ValueNotifier<int?>(null);
  final GlobalKey _eqCurveKey = GlobalKey();

  @override
  void dispose() {
    _updates.removeListener(_onRelease);
    widget.controller.removeListener(_onRelease);
    _noticeSub?.cancel();
    _eqArmed.dispose();
    super.dispose();
  }

  void _disarmIfOutside(Offset globalPos) {
    if (_eqArmed.value == null) return;
    final box = _eqCurveKey.currentContext?.findRenderObject() as RenderBox?;
    if (box == null) {
      _eqArmed.value = null;
      return;
    }
    final rect = box.localToGlobal(Offset.zero) & box.size;
    if (!rect.contains(globalPos)) _eqArmed.value = null;
  }

  @override
  Widget build(BuildContext context) {
    final controller = widget.controller;
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) {
        final s = controller.state;
        final theme = themeByName(s.theme);
        final np = s.nowPlaying;
        return Scaffold(
          appBar: AppBar(
            // No title: the device name is shown once, under the sphere, where it
            // reads as a label for the thing above it. It used to appear here as
            // well, which was the same word twice on one screen.
            actions: [
              // An update running on any track keeps running when Settings is
              // closed (UpdateCoordinator); say so here, and lead back to it.
              ListenableBuilder(
                listenable: UpdateCoordinator.forClient(controller.client),
                builder: (context, _) {
                  final upd = UpdateCoordinator.forClient(controller.client);
                  if (!upd.busy) return const SizedBox.shrink();
                  // A job (r70+) has a real percent: the Q's ring fills with
                  // it, and so does this. Before r70, or for the phone app's
                  // own download, it just turns.
                  final job = upd.job;
                  return IconButton(
                    tooltip: job != null
                        ? '${job.headline} — ${job.percent}%'
                        : 'Update in progress',
                    icon: SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(
                        value: job?.fraction,
                        strokeWidth: 2,
                        color: NexusQColors.accent,
                        backgroundColor: job != null
                            ? NexusQColors.divider
                            : null,
                      ),
                    ),
                    onPressed: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => SettingsScreen(
                          client: controller.client,
                          controller: controller,
                        ),
                      ),
                    ),
                  );
                },
              ),
              // Debug mode (Devices → Developer): quick access to the connection
              // log, right where the "Disconnected" banner appears — so the user
              // can open the evidence the moment they see the symptom.
              ValueListenableBuilder<bool>(
                valueListenable: AppLog.enabled,
                builder: (context, on, _) => on
                    ? IconButton(
                        icon: const Icon(Icons.bug_report_outlined),
                        tooltip: 'Debug log',
                        onPressed: () => Navigator.of(context).push(
                          MaterialPageRoute(
                            builder: (_) => const DebugLogScreen(),
                          ),
                        ),
                      )
                    : const SizedBox.shrink(),
              ),
              // More than one Nexus Q: go back to the picker and choose another.
              // pickerOnly, so a lone device is listed rather than auto-joined
              // (that would just bounce straight back here).
              IconButton(
                icon: const Icon(Icons.swap_horiz),
                tooltip: 'Switch Nexus Q',
                onPressed: () => Navigator.of(context).pushAndRemoveUntil(
                  MaterialPageRoute(
                    builder: (_) => const ConnectGate(pickerOnly: true),
                  ),
                  (route) => false,
                ),
              ),
              // Bluetooth pairing. The app is the Q's only input device, so this
              // is its Bluetooth settings panel — there is no other way to pair a
              // mouse or keyboard to a screenless box.
              IconButton(
                icon: const Icon(Icons.devices_other),
                tooltip: 'Devices',
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => DevicesScreen(client: controller.client),
                  ),
                ),
              ),
              // Settings: streaming-service toggles, the HDMI desktop, debug mode.
              IconButton(
                icon: const Icon(Icons.settings_outlined),
                tooltip: 'Settings',
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => SettingsScreen(
                      client: controller.client,
                      controller: controller,
                    ),
                  ),
                ),
              ),
              Padding(
                padding: const EdgeInsets.only(
                  right: NexusQSpace.standardMargin,
                ),
                child: Icon(
                  Icons.circle,
                  size: 10,
                  color: s.connected ? NexusQColors.accent : NexusQColors.dim,
                ),
              ),
            ],
          ),
          // Listener, not GestureDetector: this must see every touch regardless
          // of who wins the gesture, so a tap outside the plot always hands
          // scrolling back even if something else consumes it.
          body: Listener(
            onPointerDown: (e) => _disarmIfOutside(e.position),
            child: SafeArea(
              child: Column(
                children: [
                  if (!s.connected)
                    _ConnectionBanner(
                      reconnecting: s.reconnecting,
                      onRetry: controller.reconnectNow,
                    ),
                  ListenableBuilder(
                    listenable: _updates,
                    builder: (context, _) {
                      final rel = _updates.release?.available;
                      if (rel == null || _updates.busy) {
                        return const SizedBox.shrink();
                      }
                      return _ReleaseBanner(
                        release: rel,
                        onTap: () => _openRelease(context, rel),
                      );
                    },
                  ),
                  Expanded(
                    child: ListView(
                      padding: const EdgeInsets.fromLTRB(
                        NexusQSpace.standardMargin,
                        8,
                        NexusQSpace.standardMargin,
                        24,
                      ),
                      children: [
                        // --- the device, as the original showed it ----------------
                        const SizedBox(height: 12),
                        Center(
                          child: DeviceSphere(
                            on:
                                !s.muted &&
                                s.theme != 'off' &&
                                s.ring?.on != false,
                            colors: theme
                                .colors, // base glow reflects the LED theme palette
                            size: 184,
                          ),
                        ),
                        const SizedBox(height: 14),
                        Center(
                          child: Text(
                            s.deviceName,
                            style: TextStyle(
                              color: nameColorFor(theme),
                              fontSize: 20,
                              fontWeight: FontWeight.w300,
                            ),
                          ),
                        ),
                        if (!np.isEmpty)
                          Padding(
                            padding: const EdgeInsets.only(top: 4),
                            child: Center(
                              child: Text(
                                '${np.track} · ${np.artist}',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  color: NexusQColors.dim,
                                  fontSize: 13,
                                ),
                              ),
                            ),
                          ),
                        const SizedBox(height: 20),

                        // --- VOLUME ----------------------------------------------
                        const _SectionHeader('VOLUME'),
                        Row(
                          children: [
                            IconButton(
                              onPressed: controller.toggleMute,
                              icon: Icon(
                                s.muted ? Icons.volume_off : Icons.volume_up,
                              ),
                              color: s.muted
                                  ? NexusQColors.dim
                                  : NexusQColors.accent,
                            ),
                            Expanded(
                              child: Slider(
                                value: s.volume.toDouble(),
                                max: 100,
                                onChangeStart: (_) =>
                                    controller.beginVolumeDrag(),
                                onChanged: (v) =>
                                    controller.setVolume(v.round()),
                                onChangeEnd: (v) =>
                                    controller.commitVolume(v.round()),
                              ),
                            ),
                            SizedBox(
                              width: 36,
                              child: Text(
                                '${s.volume}',
                                textAlign: TextAlign.right,
                                style: const TextStyle(color: NexusQColors.dim),
                              ),
                            ),
                          ],
                        ),

                        // --- OUTPUT (PulseAudio sink routing) --------------------
                        const _SectionHeader('OUTPUT'),
                        _OutputSelector(
                          outputs: s.outputs,
                          active: s.output,
                          onSelect: controller.setOutput,
                        ),

                        // --- LIGHTS: ring, schedule, brightness, ambient, theme,
                        // visualisation — one category (lights_section.dart).
                        const _SectionHeader('LIGHTS'),
                        LightsSection(controller: controller),

                        // --- NOW PLAYING -----------------------------------------
                        // The buttons follow nowPlaying.transport (PROTOCOL §5):
                        // enabled only when someone can actually act on a tap —
                        // the bridge (`device`) or this phone via Spotify's Web
                        // API (`spotify-web` + a linked account). Dead-but-
                        // enabled buttons were the state of this row until 1.18.
                        const _SectionHeader('NOW PLAYING'),
                        Builder(
                          builder: (context) {
                            final route = controller.transportRoute;
                            // Enabled needs BOTH a route that can act and something
                            // to act on: at the end of a queue every button is a
                            // no-op that reports a Spotify error instead.
                            final enabled =
                                controlsEnabled(route) &&
                                !controller.nothingToPlay;
                            final dimColor = enabled
                                ? NexusQColors.white
                                : NexusQColors.dim;
                            final q = controller.queue;
                            return Column(
                              children: [
                                // What is playing, with its cover. The bridge knows
                                // the track (librespot's hook) but never the artwork
                                // in practice, and it cannot know the queue at all —
                                // so when Spotify is linked its answer is the better
                                // one and is preferred here (Petr, 2026-09-07: "nevidim
                                // vubec tam nazev toho co hraje ani artwork").
                                // Nothing loaded → nothing drawn. Not a title over a
                                // placeholder square for a song that ended minutes
                                // ago (Petr: "proste tam nic neni").
                                if (!controller.nothingToPlay)
                                  _NowPlayingCard(
                                    title: q?.current?.title.isNotEmpty == true
                                        ? q!.current!.title
                                        : np.track,
                                    subtitle:
                                        q?.current?.artist.isNotEmpty == true
                                        ? q!.current!.artist
                                        : np.artist,
                                    detail: q?.current?.album ?? np.album,
                                    artUrl:
                                        q?.current?.artUrl.isNotEmpty == true
                                        ? q!.current!.artUrl
                                        : np.artUrl,
                                    progress: controller.progress,
                                    // The LIVE flag, straight off the bridge: the
                                    // sampled one inside `progress` is as old as the
                                    // last fetch.
                                    playing: np.playing,
                                  ),
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    IconButton(
                                      onPressed: enabled
                                          ? controller.previous
                                          : null,
                                      icon: const Icon(Icons.skip_previous),
                                      color: dimColor,
                                      disabledColor: NexusQColors.dim,
                                    ),
                                    const SizedBox(width: 8),
                                    IconButton(
                                      iconSize: 40,
                                      onPressed: enabled
                                          ? controller.playPause
                                          : null,
                                      icon: Icon(
                                        np.playing
                                            ? Icons.pause_circle_filled
                                            : Icons.play_circle_filled,
                                      ),
                                      color: NexusQColors.accent,
                                      disabledColor: NexusQColors.dim,
                                    ),
                                    const SizedBox(width: 8),
                                    IconButton(
                                      onPressed: enabled
                                          ? controller.next
                                          : null,
                                      icon: const Icon(Icons.skip_next),
                                      color: dimColor,
                                      disabledColor: NexusQColors.dim,
                                    ),
                                  ],
                                ),
                                if (route == TransportRoute.spotifyUnlinked)
                                  TextButton.icon(
                                    onPressed: () =>
                                        _connectSpotify(context, controller),
                                    icon: const Icon(Icons.link, size: 16),
                                    label: Text(
                                      controller.spotify.isConfigured
                                          ? 'Connect Spotify to control playback'
                                          : 'Spotify control is not configured in this build',
                                      style: const TextStyle(fontSize: 12),
                                    ),
                                  ),
                                if (route == TransportRoute.none && !np.isEmpty)
                                  const Padding(
                                    padding: EdgeInsets.only(top: 2),
                                    child: Text(
                                      'This source can only be controlled from its own app',
                                      style: TextStyle(
                                        fontSize: 11,
                                        color: NexusQColors.dim,
                                      ),
                                    ),
                                  ),
                                // Only Spotify can say what follows; there is nothing
                                // to show for the other sources, so the header is not
                                // drawn either rather than standing over a blank.
                                if (q != null && q.upNext.isNotEmpty) ...[
                                  const SizedBox(height: 14),
                                  const _SectionHeader('UP NEXT'),
                                  for (final t in q.upNext)
                                    _UpNextRow(track: t),
                                ],
                              ],
                            );
                          },
                        ),

                        // --- EQ --------------------------------------------------
                        // Last, and the ONLY place it lives: it is the tallest
                        // control here and the least often touched, and a drag
                        // inside the curve has to win over the page scroll, so it
                        // does not belong in the middle of the list.
                        const _SectionHeader('EQUALIZER'),
                        EqCard(
                          client: controller.client,
                          armed: _eqArmed,
                          curveKey: _eqCurveKey,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

/// A slim Holo-dark strip under the app bar while the device link is down:
/// spinner + "reconnecting" while the controller retries on its own, a wifi-off
/// glyph once it is merely waiting (backgrounded), and a manual Retry that is
/// always available — the screen stays alive instead of appearing frozen.
/// "A new release is ready": one line under the app bar, the version and the
/// headline, opening the "what's new" sheet with its Update button.
class _ReleaseBanner extends StatelessWidget {
  const _ReleaseBanner({required this.release, required this.onTap});
  final Release release;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: NexusQColors.accent.withValues(alpha: 0.12),
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(
            horizontal: NexusQSpace.standardMargin,
            vertical: 10,
          ),
          child: Row(
            children: [
              const Icon(
                Icons.auto_awesome,
                size: 20,
                color: NexusQColors.accent,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Nexus Q ${release.version} is ready',
                      style: const TextStyle(
                        color: NexusQColors.white,
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    Text(
                      release.headline,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: NexusQColors.dim,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
              const Text(
                "What's new",
                style: TextStyle(color: NexusQColors.accent, fontSize: 13),
              ),
              const Icon(Icons.chevron_right, color: NexusQColors.accent),
            ],
          ),
        ),
      ),
    );
  }
}

class _ConnectionBanner extends StatelessWidget {
  const _ConnectionBanner({required this.reconnecting, required this.onRetry});
  final bool reconnecting;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
        horizontal: NexusQSpace.standardMargin,
        vertical: 6,
      ),
      decoration: const BoxDecoration(
        color: NexusQColors.surface,
        border: Border(bottom: BorderSide(color: NexusQColors.divider)),
      ),
      child: Row(
        children: [
          if (reconnecting)
            const SizedBox(
              width: 14,
              height: 14,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                color: NexusQColors.accent,
              ),
            )
          else
            const Icon(Icons.wifi_off, size: 16, color: NexusQColors.dim),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              reconnecting ? 'Connection lost — reconnecting…' : 'Disconnected',
              style: const TextStyle(color: NexusQColors.dim, fontSize: 13),
            ),
          ),
          TextButton(onPressed: onRetry, child: const Text('Retry')),
        ],
      ),
    );
  }
}

/// Audio-output routing as a Holo-dark segmented control: one pill per available
/// PA sink (speaker / optical / HDMI), the active one glowing Holo-Blue. Selecting
/// one calls `setOutput`, which re-routes whatever is playing (input-agnostic).
/// Unavailable outputs render dimmed and non-tappable.
class _OutputSelector extends StatelessWidget {
  const _OutputSelector({
    required this.outputs,
    required this.active,
    required this.onSelect,
  });
  final List<AudioOutput> outputs;
  final String active;
  final ValueChanged<String> onSelect;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        for (final o in outputs) ...[
          Expanded(
            child: _OutputPill(
              output: o,
              selected: o.id == active,
              onTap: o.available ? () => onSelect(o.id) : null,
            ),
          ),
          if (o != outputs.last) const SizedBox(width: 10),
        ],
      ],
    );
  }
}

class _OutputPill extends StatelessWidget {
  const _OutputPill({required this.output, required this.selected, this.onTap});
  final AudioOutput output;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final enabled = onTap != null;
    final fg = !enabled
        ? NexusQColors.divider
        : selected
        ? NexusQColors.accent
        : NexusQColors.dim;
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 12),
        decoration: BoxDecoration(
          color: selected ? NexusQColors.accent.withValues(alpha: 0.10) : null,
          borderRadius: BorderRadius.circular(6),
          border: Border.all(
            color: selected ? NexusQColors.accent : NexusQColors.divider,
            width: selected ? 2 : 1,
          ),
          boxShadow: selected
              ? [
                  BoxShadow(
                    color: NexusQColors.accent.withValues(alpha: 0.5),
                    blurRadius: 8,
                  ),
                ]
              : null,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(output.icon, size: 22, color: fg),
            const SizedBox(height: 6),
            Text(
              output.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 11, color: fg),
            ),
          ],
        ),
      ),
    );
  }
}

/// A Holo-style section header: a Holo-Blue label over a thin divider — matching
/// the original device-settings screens.
class _SectionHeader extends StatelessWidget {
  const _SectionHeader(this.label);
  final String label;
  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 20, bottom: 4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(
              color: NexusQColors.accent,
              fontSize: 12,
              fontWeight: FontWeight.w500,
              letterSpacing: 1.2,
            ),
          ),
          const SizedBox(height: 4),
          Container(height: 1, color: NexusQColors.divider),
        ],
      ),
    );
  }
}

/// The current track: cover, title, artist, album. Falls back to a placeholder
/// square when there is no artwork — a row that changes height as covers load
/// and fail is worse than one that always reserves the same space.
class _NowPlayingCard extends StatelessWidget {
  const _NowPlayingCard({
    required this.title,
    required this.subtitle,
    required this.detail,
    required this.artUrl,
    this.progress,
    this.playing = false,
  });

  final String title, subtitle, detail, artUrl;

  /// Only Spotify reports a position; without one the card simply has no bar
  /// rather than a bar stuck at zero.
  final SpotifyProgress? progress;

  /// Whether it is playing RIGHT NOW, from the bridge's event stream rather
  /// than from the position sample.
  final bool playing;

  @override
  Widget build(BuildContext context) {
    // Reached only if something claimed to be playing but named nothing; the
    // caller already skips the card when nothing is loaded.
    if (title.isEmpty && subtitle.isEmpty) return const SizedBox.shrink();
    final row = Row(
      children: [
        _Cover(url: artUrl, size: 64),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(color: NexusQColors.white, fontSize: 16),
              ),
              if (subtitle.isNotEmpty)
                Text(
                  subtitle,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: NexusQColors.dim, fontSize: 13),
                ),
              if (detail.isNotEmpty)
                Text(
                  detail,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: NexusQColors.dim, fontSize: 11),
                ),
            ],
          ),
        ),
      ],
    );
    final p = progress;
    if (p == null) {
      return Padding(padding: const EdgeInsets.only(bottom: 10), child: row);
    }
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        children: [
          row,
          const SizedBox(height: 8),
          _ProgressBar(progress: p, playing: playing),
        ],
      ),
    );
  }
}

/// The position bar. Ticks LOCALLY off one sampled position — asking Spotify
/// every second would be rude to the rate limiter and no smoother — and stops
/// ticking when paused or off-screen, so a backgrounded app costs nothing.
class _ProgressBar extends StatefulWidget {
  const _ProgressBar({required this.progress, required this.playing});
  final SpotifyProgress progress;

  /// Live, from the bridge. The sample inside [progress] can be up to one
  /// refresh old, so a pause would otherwise keep the bar moving.
  final bool playing;

  @override
  State<_ProgressBar> createState() => _ProgressBarState();
}

class _ProgressBarState extends State<_ProgressBar> {
  Timer? _tick;

  /// The instant playback stopped. While set, the bar reads the position AS OF
  /// then, so it freezes the moment the button is pressed instead of waiting
  /// for the re-sample to come back from Spotify.
  DateTime? _frozenAt;

  @override
  void initState() {
    super.initState();
    _arm();
  }

  @override
  void didUpdateWidget(_ProgressBar old) {
    super.didUpdateWidget(old);
    // A fresh sample supersedes any freeze: it already knows where the track
    // is and whether it moves.
    if (!identical(old.progress, widget.progress)) _frozenAt = null;
    _arm();
  }

  /// The LIVE flag decides motion, on its own. Requiring the sampled one to
  /// agree made the bar stand still whenever Spotify had not caught up with a
  /// resume yet.
  bool get _moving => widget.playing;

  void _arm() {
    _tick?.cancel();
    if (!_moving) {
      _frozenAt ??= DateTime.now(); // hold the position it had at this moment
      return;
    }
    _frozenAt = null;
    _tick = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    _tick?.cancel();
    super.dispose();
  }

  static String _mmss(Duration d) {
    final m = d.inMinutes;
    final sec = d.inSeconds.remainder(60).toString().padLeft(2, '0');
    return '$m:$sec';
  }

  @override
  Widget build(BuildContext context) {
    // Up to the freeze instant the track WAS running, so the position is
    // computed as playing either way; what changes is how far "now" is. A
    // fresh sample taken while paused has sampledAt ≈ the freeze, so the two
    // agree to within the round trip.
    final now = _frozenAt ?? DateTime.now();
    final f = widget.progress.fractionAt(now, playing: true);
    final pos = widget.progress.positionAt(now, playing: true);
    final total = Duration(milliseconds: widget.progress.durationMs);
    return Column(
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(2),
          child: LinearProgressIndicator(
            value: f,
            minHeight: 3,
            backgroundColor: NexusQColors.divider,
            valueColor: const AlwaysStoppedAnimation(NexusQColors.accent),
          ),
        ),
        const SizedBox(height: 4),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              _mmss(pos),
              style: const TextStyle(color: NexusQColors.dim, fontSize: 10),
            ),
            if (widget.progress.durationMs > 0)
              Text(
                _mmss(total),
                style: const TextStyle(color: NexusQColors.dim, fontSize: 10),
              ),
          ],
        ),
      ],
    );
  }
}

class _UpNextRow extends StatelessWidget {
  const _UpNextRow({required this.track});
  final SpotifyTrack track;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      children: [
        _Cover(url: track.artUrl, size: 36),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                track.title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(color: NexusQColors.white, fontSize: 13),
              ),
              if (track.artist.isNotEmpty)
                Text(
                  track.artist,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: NexusQColors.dim, fontSize: 11),
                ),
            ],
          ),
        ),
      ],
    ),
  );
}

/// A cover thumbnail. Network images fail routinely — no artwork on the
/// release, a captive portal, no route while the Q is on USB-gadget net — so
/// the failure case is a quiet placeholder, never a broken-image glyph.
class _Cover extends StatelessWidget {
  const _Cover({required this.url, required this.size});
  final String url;
  final double size;

  @override
  Widget build(BuildContext context) {
    final placeholder = Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: NexusQColors.surface,
        borderRadius: BorderRadius.circular(4),
      ),
      child: Icon(Icons.music_note, size: size * 0.45, color: NexusQColors.dim),
    );
    if (url.isEmpty) return placeholder;
    return ClipRRect(
      borderRadius: BorderRadius.circular(4),
      child: Image.network(
        url,
        width: size,
        height: size,
        fit: BoxFit.cover,
        errorBuilder: (_, _, _) => placeholder,
        loadingBuilder: (c, child, p) => p == null ? child : placeholder,
      ),
    );
  }
}
