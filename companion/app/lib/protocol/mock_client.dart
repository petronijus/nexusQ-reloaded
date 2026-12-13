import 'dart:async';
import 'client.dart';

/// In-process fake device implementing PROTOCOL.md v1, so the app runs and the
/// UI can be developed without the real bridge/hardware. Mirrors the real
/// request/response + event semantics.
class MockClient implements NexusQClient {
  final _events = StreamController<NexusQEvent>.broadcast();
  final _conn = StreamController<bool>.broadcast();
  Timer? _trackTimer;

  int _volume = 42;
  bool _muted = false;
  int _brightness = 200;
  String _theme = 'blue';
  String _scene = 'waveform';
  String _output = 'speaker';
  // The LED ring switch + schedule, with the bridge's rules (PROTOCOL §4):
  // a manual switch disables the schedule; enabling one applies it at once
  // (the mock's clock is always "synced" and it is always daytime).
  bool _ringOn = true;
  // Ambient brightness: the mock is always at midday, so the level is the max.
  bool _ambient = false;
  bool _wifi = true;
  bool _bt = true;
  Map<String, dynamic> _ringSchedule = {
    'enabled': false,
    'off': '23:00',
    'on': '07:00',
  };
  bool _playing = true;
  int _trackIdx = 0;
  // Mirrors the device's 7-band parametric EQ (PROTOCOL §14) closely enough that
  // widget tests exercise the real shapes: bands in, bands out, plus the
  // bass_db/treble_db compatibility view.
  static const _eqDefaults = [
    ['lowshelf', 100.0],
    ['peaking', 200.0],
    ['peaking', 430.0],
    ['peaking', 900.0],
    ['peaking', 1800.0],
    ['peaking', 3800.0],
    ['highshelf', 8000.0],
  ];
  late final List<Map<String, dynamic>> _eqBands = [
    for (final d in _eqDefaults)
      {
        'type': d[0],
        'freq_hz': d[1],
        'gain_db': 0.0,
        'q': d[0] == 'peaking' ? 0.707 : 1.0,
        'enabled': true,
      },
  ];
  double _eqPreamp = 0.0;

  double get _eqHeadroom {
    var peak = 0.0;
    for (final b in _eqBands) {
      final g = (b['gain_db'] as num).toDouble();
      if ((b['enabled'] as bool) && g > peak) peak = g;
    }
    return double.parse((peak + _eqPreamp).toStringAsFixed(2));
  }

  int _eqShelf(String type) => _eqBands.indexWhere((b) => b['type'] == type);

  /// Presets the fake device holds: the ones it ships with, plus the ones
  /// "saved" on it. Same shape and order as the daemon (PROTOCOL §14.5) —
  /// built-ins first, every entry flagged — so a card that works against this
  /// works against a real Q.
  final List<Map<String, dynamic>> _eqUserPresets = [];

  List<Map<String, dynamic>> get _eqBuiltinPresets => [
    {
      'id': 'flat',
      'label': 'Flat',
      'preamp_db': 0.0,
      'builtin': true,
      'bands': [
        for (final b in _eqBands) {...b, 'gain_db': 0.0},
      ],
    },
    {
      'id': 'bass',
      'label': 'Bass boost',
      'preamp_db': -6.0,
      'builtin': true,
      'bands': [
        for (var i = 0; i < _eqBands.length; i++)
          {..._eqBands[i], 'gain_db': i == 0 ? 6.0 : 0.0},
      ],
    },
  ];

  Map<String, dynamic> get _eqPresets => {
    'presets': [..._eqBuiltinPresets, ..._eqUserPresets],
  };

  /// Same derivation as the daemon: unicode-alnum kept, everything else a
  /// separator, collapsed and trimmed.
  static String _userPresetId(String name) {
    final alnum = RegExp(r'[\p{L}\p{N}]', unicode: true);
    final raw = name
        .trim()
        .toLowerCase()
        .split('')
        .map((c) => alnum.hasMatch(c) ? c : '-')
        .join();
    final slug = raw.split('-').where((x) => x.isNotEmpty).join('-');
    if (slug.isEmpty) return '';
    return 'u:${slug.length > 32 ? slug.substring(0, 32) : slug}';
  }

  Map<String, dynamic> get _eqState => {
    'supported': true,
    'bands': [for (final b in _eqBands) Map<String, dynamic>.from(b)],
    'preamp_db': _eqPreamp,
    'headroom_db': _eqHeadroom,
    'max_bands': _eqBands.length,
    'limits': {
      'gain_db': 12.0,
      'freq_hz': [20.0, 20000.0],
      'q': [0.3, 8.0],
      'preamp_db': [-24.0, 0.0],
    },
    'bass_db': _eqBands[_eqShelf('lowshelf')]['gain_db'],
    'treble_db': _eqBands[_eqShelf('highshelf')]['gain_db'],
  };

  // diagnostics mode (PROTOCOL §16): the wall-clock end, null while off
  DateTime? _diagUntil;

  Map<String, dynamic> get _diagnostics {
    final now = DateTime.now().toUtc();
    final on = _diagUntil != null && _diagUntil!.isAfter(now);
    return {
      'enabled': on,
      'until': on ? _diagUntil!.millisecondsSinceEpoch ~/ 1000 : null,
      'remainingS': on ? _diagUntil!.difference(now).inSeconds : 0,
      'endedAt': null,
      'maxHours': 72,
      'services': [
        {
          'id': 'spotify',
          'name': 'Spotify Connect',
          'running': true,
          'verbose': on,
        },
        {
          'id': 'airplay',
          'name': 'AirPlay',
          'running': false,
          'verbose': false,
        },
      ],
      'pending': <String>[],
    };
  }

  static const _outputs = [
    {
      'id': 'speaker',
      'label': 'Speaker',
      'sink': 'alsa_output.platform-sound-tas5713.stereo-fallback',
      'available': true,
    },
    {
      'id': 'spdif',
      'label': 'Optical',
      'sink': 'alsa_output.platform-sound-spdif.stereo-fallback',
      'available': true,
    },
  ];

  static const _tracks = [
    {
      'artist': 'Boards of Canada',
      'track': 'Roygbiv',
      'album': 'Music Has the Right to Children',
    },
    {'artist': 'Tycho', 'track': 'Awake', 'album': 'Awake'},
    {'artist': 'Jon Hopkins', 'track': 'Open Eye Signal', 'album': 'Immunity'},
    {'artist': 'Bonobo', 'track': 'Kerala', 'album': 'Migration'},
  ];

  @override
  Stream<NexusQEvent> get events => _events.stream;
  @override
  Stream<bool> get connection => _conn.stream;

  /// In-process — the "link" can never drop, so no reconnect/heartbeat/resume
  /// supervision is wanted (and none of it must run under plain `test()`).
  @override
  bool get needsSupervision => false;

  @override
  void disconnect() {
    /* nothing to tear down — the mock link is permanent */
  }

  @override
  Future<void> connect() async {
    await Future<void>.delayed(const Duration(milliseconds: 300));
    _conn.add(true);
    // simulate track changes while "playing"
    _trackTimer = Timer.periodic(const Duration(seconds: 20), (_) {
      if (_playing) {
        _trackIdx = (_trackIdx + 1) % _tracks.length;
        _emitNowPlaying();
      }
    });
  }

  Map<String, dynamic> get _nowPlaying => {
    'playing': _playing,
    ..._tracks[_trackIdx],
    'artUrl': '',
    'source': 'spotify',
    'transport': 'spotify-web',
  };

  Map<String, dynamic> get _state => {
    'volume': _volume,
    'muted': _muted,
    'brightness': _brightness,
    'theme': _theme,
    'scene': _scene,
    'output': _output,
    'nowPlaying': _nowPlaying,
    'name': 'Nexus Q (mock)',
    'ring': _ring,
    'ambient': _ambientState,
  };

  /// The demo Q sits on a cable, so its Wi-Fi may go off.
  Map<String, dynamic> get _networkState => {
    'wifi': {
      'enabled': _wifi,
      'wanted': _wifi,
      'fallback': false,
      'connected': _wifi,
      'ssid': _wifi ? 'Home' : null,
      'signal': _wifi ? 72 : null,
      'ip': _wifi ? '192.168.1.41' : null,
    },
    'ethernet': {'link': true, 'ip': '192.168.1.40', 'lan': true},
    'bluetooth': {'enabled': _bt, 'wanted': _bt, 'available': true},
  };

  Map<String, dynamic> get _ambientState => {
    'enabled': _ambient,
    'level': _brightness,
    'location': {'zone': 'Europe/Prague', 'lat': 50.08, 'lon': 14.43},
    'clockSynced': true,
  };

  Map<String, dynamic> get _ring => {
    'on': _ringOn,
    'schedule': Map<String, dynamic>.from(_ringSchedule),
    'clockSynced': true,
  };

  Map<String, dynamic> _emitRing() {
    final r = _ring;
    _events.add(NexusQEvent('ringChanged', r));
    return r;
  }

  static final _hhmm = RegExp(r'^([01]\d|2[0-3]):[0-5]\d$');

  void _emitVolume() => _events.add(
    NexusQEvent('volumeChanged', {'volume': _volume, 'muted': _muted}),
  );
  void _emitNowPlaying() =>
      _events.add(NexusQEvent('nowPlayingChanged', _nowPlaying));

  @override
  Future<Map<String, dynamic>> call(
    String method, [
    Map<String, dynamic>? params,
  ]) async {
    final p = params ?? const {};
    switch (method) {
      case 'subscribe':
        return {
          'subscribed': ['*'],
        };
      case 'getState':
        return _state;
      case 'getDeviceInfo':
        return {
          'name': 'Nexus Q (mock)',
          'model': 'steelhead',
          'serial': 'MOCK0001',
          'id': 'nexusq_mock',
          'swVersion': 'dev',
          'hostname': 'nexusq-mock',
        };
      case 'getUpdateStatus':
        // The demo device waits for a release, so the card can be seen (and
        // tested) without a Q.
        return {
          'id': 'nexusq_mock',
          'checkedAt': 1790086400,
          'available': {
            'version': '2.0.0',
            'date': '2026-10-01',
            'headline': 'Quieter, a smarter ring, and one volume everywhere',
            'items': [
              {
                'icon': 'power',
                'title': 'Quiet when idle',
                'text': 'The Q sleeps deeper when nothing plays.',
              },
              {
                'icon': 'sound',
                'title': 'One volume everywhere',
                'text':
                    'Spotify, AirPlay, the app and the dome move the same one.',
              },
            ],
          },
          'current': null,
          'error': null,
        };
      case 'setVolume':
        _volume = (p['volume'] as num).round().clamp(0, 100);
        _muted = false;
        _emitVolume();
        return {'volume': _volume, 'muted': _muted};
      case 'adjustVolume':
        _volume = (_volume + (p['steps'] as num).round()).clamp(0, 100);
        _emitVolume();
        return {'volume': _volume, 'muted': _muted};
      case 'setMuted':
        _muted = p['muted'] as bool;
        _emitVolume();
        return {'volume': _volume, 'muted': _muted};
      case 'toggleMute':
        _muted = !_muted;
        _emitVolume();
        return {'volume': _volume, 'muted': _muted};
      case 'setTheme':
        _theme = p['theme'] as String;
        _events.add(NexusQEvent('themeChanged', {'theme': _theme}));
        return {'theme': _theme};
      case 'setScene':
        _scene = p['scene'] as String;
        _events.add(NexusQEvent('sceneChanged', {'scene': _scene}));
        return {'scene': _scene};
      case 'listOutputs':
        return {'outputs': _outputs, 'active': _output};
      case 'setOutput':
        final id = p['output'] as String;
        if (!_outputs.any((o) => o['id'] == id)) {
          throw NexusQError('bad_request', 'unknown output $id');
        }
        _output = id;
        _events.add(NexusQEvent('outputChanged', {'output': _output}));
        return {'output': _output};
      case 'getAmbient':
        return _ambientState;
      case 'setAmbient':
        if (p['enabled'] is! bool) {
          throw NexusQError('bad_request', 'enabled must be a boolean');
        }
        _ambient = p['enabled'] as bool;
        final a = _ambientState;
        _events.add(NexusQEvent('ambientChanged', a));
        return a;
      case 'getNetwork':
        return _networkState;
      case 'setWifiEnabled':
      case 'setBluetoothEnabled':
        if (p['enabled'] is! bool) {
          throw NexusQError('bad_request', 'enabled must be true or false');
        }
        if (method == 'setWifiEnabled') {
          _wifi = p['enabled'] as bool;
        } else {
          _bt = p['enabled'] as bool;
        }
        final n = _networkState;
        _events.add(NexusQEvent('networkChanged', n));
        return n;
      case 'getDiagnostics':
        return _diagnostics;
      case 'setDiagnostics':
        final hours = p['hours'] ?? 24;
        if (p['enabled'] is! bool ||
            hours is! num ||
            hours <= 0 ||
            hours > 72) {
          throw NexusQError(
            'bad_request',
            'enabled (bool) and hours in (0, 72] required',
          );
        }
        _diagUntil = p['enabled'] as bool
            ? DateTime.now().toUtc().add(
                Duration(seconds: (hours * 3600).round()),
              )
            : null;
        final d = _diagnostics;
        _events.add(NexusQEvent('diagnosticsChanged', d));
        return d;
      case 'getRing':
        return _ring;
      case 'setRing':
        if (p['on'] is! bool) {
          throw NexusQError('bad_request', 'on must be a boolean');
        }
        _ringOn = p['on'] as bool;
        _ringSchedule = {..._ringSchedule, 'enabled': false};
        return _emitRing();
      case 'setRingSchedule':
        final off = p['off'] ?? _ringSchedule['off'];
        final on = p['on'] ?? _ringSchedule['on'];
        if (p['enabled'] is! bool ||
            off is! String ||
            on is! String ||
            !_hhmm.hasMatch(off) ||
            !_hhmm.hasMatch(on) ||
            off == on) {
          throw NexusQError('bad_request', 'bad schedule');
        }
        _ringSchedule = {'enabled': p['enabled'], 'off': off, 'on': on};
        if (p['enabled'] == true) _ringOn = true;
        return _emitRing();
      case 'setBrightness':
        _brightness = (p['brightness'] as num).round().clamp(0, 255);
        _events.add(
          NexusQEvent('brightnessChanged', {'brightness': _brightness}),
        );
        return {'brightness': _brightness};
      case 'playPause':
        _playing = !_playing;
        _emitNowPlaying();
        return {'playing': _playing};
      case 'next':
        _trackIdx = (_trackIdx + 1) % _tracks.length;
        _emitNowPlaying();
        return {};
      case 'previous':
        _trackIdx = (_trackIdx - 1 + _tracks.length) % _tracks.length;
        _emitNowPlaying();
        return {};
      case 'getEq':
        return _eqState;
      case 'setEq':
        final bands = p['bands'];
        if (bands != null) {
          if (bands is! List) {
            throw NexusQError('bad_params', 'bands must be a list');
          }
          for (var i = 0; i < bands.length && i < _eqBands.length; i++) {
            final b = bands[i];
            if (b is! Map) continue;
            for (final k in ['freq_hz', 'gain_db', 'q']) {
              final v = b[k];
              if (v is num) _eqBands[i][k] = v.toDouble();
            }
            if (b['enabled'] is bool) _eqBands[i]['enabled'] = b['enabled'];
          }
        }
        for (final e in [
          ['bass_db', 'lowshelf'],
          ['treble_db', 'highshelf'],
        ]) {
          final v = p[e[0]];
          if (v != null) {
            if (v is! num) {
              throw NexusQError('bad_params', '${e[0]} must be a number');
            }
            _eqBands[_eqShelf(e[1])]['gain_db'] = v.toDouble().clamp(
              -12.0,
              12.0,
            );
          }
        }
        if (p['preamp_db'] is num) {
          _eqPreamp = (p['preamp_db'] as num).toDouble().clamp(-24.0, 0.0);
        }
        if (p['auto_preamp'] == true) {
          _eqPreamp = 0;
          _eqPreamp = _eqHeadroom > 0 ? -_eqHeadroom : 0;
        }
        _events.add(NexusQEvent('eqChanged', _eqState));
        return _eqState;
      case 'listEqPresets':
        return _eqPresets;
      case 'saveEqPreset':
        final name = (p['name'] as String? ?? '').trim();
        final id = _userPresetId(name);
        if (id.isEmpty) {
          throw NexusQError('bad_params', 'name must be a non-empty string');
        }
        final entry = {
          'id': id,
          'label': name,
          'builtin': false,
          'preamp_db': (p['preamp_db'] as num?)?.toDouble() ?? _eqPreamp,
          'bands': [
            for (var i = 0; i < _eqBands.length; i++)
              {
                ..._eqBands[i],
                ...?((p['bands'] as List?)?.elementAtOrNull(i) as Map?)
                    ?.cast<String, dynamic>(),
              },
          ],
        };
        // Saving the same name replaces, exactly as the daemon does (§14.6).
        final at = _eqUserPresets.indexWhere((e) => e['id'] == id);
        if (at >= 0) {
          _eqUserPresets[at] = entry;
        } else {
          _eqUserPresets.add(entry);
        }
        _events.add(NexusQEvent('eqPresetsChanged', _eqPresets));
        return {..._eqPresets, 'id': id};
      case 'deleteEqPreset':
        final delId = p['id'] as String? ?? '';
        if (!delId.startsWith('u:')) {
          throw NexusQError('bad_params', 'built-in presets cannot be deleted');
        }
        final before = _eqUserPresets.length;
        _eqUserPresets.removeWhere((e) => e['id'] == delId);
        if (_eqUserPresets.length == before) {
          throw NexusQError('bad_params', 'no saved preset $delId');
        }
        _events.add(NexusQEvent('eqPresetsChanged', _eqPresets));
        return _eqPresets;
      default:
        throw NexusQError('unknown_method', method);
    }
  }

  @override
  void notify(String method, [Map<String, dynamic>? params]) {
    call(method, params);
  }

  @override
  Future<void> close() async {
    _trackTimer?.cancel();
    await _events.close();
    await _conn.close();
  }
}
