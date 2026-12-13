import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexusq_companion/protocol/client.dart';
import 'package:nexusq_companion/protocol/models.dart';
import 'package:nexusq_companion/protocol/tcp_client.dart';
import 'package:nexusq_companion/state/device_controller.dart';
import 'package:nexusq_companion/widgets/network_section.dart';

/// Settings > Network (PROTOCOL §7c, control r80). Pinned: the app follows
/// the Q to its other address when the link it uses goes away (Wi-Fi switched
/// off, or the cable pulled while Wi-Fi comes back); the Wi-Fi switch cannot
/// be turned off without the cable; a refusal from the Q is shown, not
/// swallowed.

Map<String, dynamic> snap({
  bool wifi = true,
  bool lan = true,
  bool bt = true,
  bool fallback = false,
}) => {
  'wifi': {
    'enabled': wifi,
    'wanted': wifi,
    'fallback': fallback,
    'ssid': wifi ? 'Home' : null,
    'signal': wifi ? 70 : null,
    'ip': wifi ? '127.0.0.1' : null,
  },
  'ethernet': {'link': lan, 'ip': lan ? '127.0.0.2' : null, 'lan': lan},
  'bluetooth': {'enabled': bt, 'wanted': bt, 'available': true},
};

class _Client implements NexusQClient {
  _Client(this.state);
  Map<String, dynamic> state;
  final calls = <String>[];
  final _events = StreamController<NexusQEvent>.broadcast();
  final _conn = StreamController<bool>.broadcast();

  @override
  Stream<NexusQEvent> get events => _events.stream;
  @override
  Stream<bool> get connection => _conn.stream;
  @override
  bool get needsSupervision => false;
  @override
  Future<void> connect() async => _conn.add(true);
  @override
  Future<void> close() async {}
  @override
  void disconnect() {}
  @override
  void notify(String method, [Map<String, dynamic>? params]) {}

  @override
  Future<Map<String, dynamic>> call(
    String method, [
    Map<String, dynamic>? params,
  ]) async {
    calls.add(method);
    switch (method) {
      case 'getNetwork':
        return state;
      case 'setWifiEnabled':
        if (params!['enabled'] == false &&
            (state['ethernet'] as Map)['lan'] != true) {
          throw NexusQError('conflict', 'connect the cable first');
        }
        state = snap(wifi: params['enabled'] as bool);
        return state;
      case 'setBluetoothEnabled':
        state = snap(bt: params!['enabled'] as bool);
        return state;
    }
    return const {};
  }
}

void main() {
  test('NetworkState reads the snapshot', () {
    final n = NetworkState.fromJson(snap(fallback: true));
    expect(n.wifiEnabled, isTrue);
    expect(n.wifiFallback, isTrue);
    expect(n.ssid, 'Home');
    expect(n.ethLan, isTrue);
    expect(n.addresses, ['127.0.0.2', '127.0.0.1']);
    expect(NetworkState.fromJson(snap(wifi: false)).addresses, ['127.0.0.2']);
  });

  test('a failed dial moves on to the Q\'s next address', () async {
    final server = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    addTearDown(server.close);
    server.listen((s) {
      s
          .cast<List<int>>()
          .transform(utf8.decoder)
          .transform(const LineSplitter())
          .listen((l) {
            final id = (jsonDecode(l) as Map)['id'];
            s.write('${jsonEncode({'id': id, 'ok': true, 'result': {}})}\n');
          });
    });
    // 127.0.0.3 refuses: the server listens on 127.0.0.1 only.
    final c = TcpClient(host: '127.0.0.3', port: server.port);
    addTearDown(c.close);
    c.knowAddresses(['127.0.0.1']);
    expect(c.host, '127.0.0.3'); // the current address stays first
    await expectLater(c.connect(), throwsA(anything));
    expect(c.host, '127.0.0.1');
    await c.connect();
  });

  test('Wi-Fi off makes the next dial go to the cable', () async {
    final c = TcpClient(host: '127.0.0.1');
    c.knowAddresses(['127.0.0.2', '127.0.0.1'], prefer: '127.0.0.2');
    expect(c.host, '127.0.0.2');
    c.knowAddresses(['127.0.0.2', '127.0.0.1']);
    expect(c.host, '127.0.0.2'); // no prefer: stays where it is
  });

  testWidgets('the Wi-Fi switch is locked on without the cable', (t) async {
    final client = _Client(snap(lan: false));
    final ctrl = DeviceController(client);
    await ctrl.refreshNetwork();
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(body: NetworkSection(controller: ctrl)),
      ),
    );
    final sw = t.widget<SwitchListTile>(find.byKey(const Key('network-wifi')));
    expect(sw.value, isTrue);
    expect(sw.onChanged, isNull);
    expect(find.textContaining('connect the cable first'), findsOneWidget);
  });

  testWidgets('Wi-Fi off with the cable', (t) async {
    final client = _Client(snap());
    final ctrl = DeviceController(client);
    await ctrl.refreshNetwork();
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(body: NetworkSection(controller: ctrl)),
      ),
    );
    await t.tap(find.byKey(const Key('network-wifi')));
    await t.pumpAndSettle();
    expect(client.calls, contains('setWifiEnabled'));
    expect(ctrl.network!.wifiEnabled, isFalse);
    expect(find.textContaining('cable only'), findsOneWidget);
  });

  testWidgets('a refusal from the Q is shown', (t) async {
    final client = _Client(snap());
    final ctrl = DeviceController(client);
    await ctrl.refreshNetwork();
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(body: NetworkSection(controller: ctrl)),
      ),
    );
    client.state = snap(lan: false); // the cable went between read and tap
    await t.tap(find.byKey(const Key('network-wifi')));
    await t.pumpAndSettle();
    expect(find.textContaining('with a cable first'), findsOneWidget);
    expect(ctrl.network!.wifiEnabled, isTrue);
  });

  testWidgets('Bluetooth off', (t) async {
    final client = _Client(snap());
    final ctrl = DeviceController(client);
    await ctrl.refreshNetwork();
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(body: NetworkSection(controller: ctrl)),
      ),
    );
    await t.tap(find.byKey(const Key('network-bluetooth')));
    await t.pumpAndSettle();
    expect(ctrl.network!.btEnabled, isFalse);
  });

  group('Wi-Fi off asks whether this phone reaches the cable', () {
    late ServerSocket server;
    late List<String> methods;
    setUp(() async {
      methods = [];
      server = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      server.listen((s) {
        s
            .cast<List<int>>()
            .transform(utf8.decoder)
            .transform(const LineSplitter())
            .listen((l) {
              final m = jsonDecode(l) as Map;
              methods.add(m['method'] as String);
              final result = m['method'] == 'subscribe'
                  ? <String, dynamic>{}
                  : snap(wifi: m['method'] != 'setWifiEnabled');
              s.write(
                '${jsonEncode({'id': m['id'], 'ok': true, 'result': result})}\n',
              );
            });
      });
    });
    tearDown(() => server.close());

    Future<(DeviceController, TcpClient)> connected(bool reachable) async {
      final c = TcpClient(host: '127.0.0.1', port: server.port);
      await c.connect();
      final ctrl = DeviceController(c, reach: (h, p) async => reachable);
      await ctrl.refreshNetwork();
      return (ctrl, c);
    }

    test('unreachable: nothing is sent, Wi-Fi stays', () async {
      final (ctrl, c) = await connected(false);
      addTearDown(c.close);
      await expectLater(
        ctrl.setWifiEnabled(false),
        throwsA(
          isA<NexusQError>().having((e) => e.code, 'code', 'unreachable'),
        ),
      );
      expect(methods, isNot(contains('setWifiEnabled')));
      expect(c.host, '127.0.0.1');
    });

    test('reachable: off, and the next dial goes to the cable', () async {
      final (ctrl, c) = await connected(true);
      addTearDown(c.close);
      await ctrl.setWifiEnabled(false);
      expect(methods, contains('setWifiEnabled'));
      expect(c.host, '127.0.0.2');
    });
  });

  test('a bridge without getNetwork is asked once', () async {
    final client = _Client(snap());
    final ctrl = DeviceController(_Unknown(client));
    await ctrl.refreshNetwork();
    await ctrl.refreshNetwork();
    expect(ctrl.network, isNull);
    expect(client.calls.where((m) => m == 'getNetwork').length, 1);
  });
}

class _Unknown implements NexusQClient {
  _Unknown(this.inner);
  final _Client inner;
  @override
  Stream<NexusQEvent> get events => inner.events;
  @override
  Stream<bool> get connection => inner.connection;
  @override
  bool get needsSupervision => false;
  @override
  Future<void> connect() => inner.connect();
  @override
  Future<void> close() => inner.close();
  @override
  void disconnect() {}
  @override
  void notify(String method, [Map<String, dynamic>? params]) {}
  @override
  Future<Map<String, dynamic>> call(
    String method, [
    Map<String, dynamic>? params,
  ]) async {
    inner.calls.add(method);
    throw NexusQError('unknown_method', method);
  }
}
