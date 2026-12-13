// The volume slider holds still while it is dragged (GitHub #12).
//
// A drag reports ~30 steps a second. The bridge answers every setVolume with
// a volumeChanged, and those answers arrive after the thumb has moved on:
// applied to the state, they threw the thumb back to levels the drag had
// left. While a drag is on, and until the Q confirms the level it ended on,
// the slider's own value stands; mute from events still applies. Steps go
// out at most once per volumeSendGap, always ending with the newest.
import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:nexusq_companion/protocol/client.dart';
import 'package:nexusq_companion/state/device_controller.dart';

class FakeBridge implements NexusQClient {
  final sent = <int>[];
  final _events = StreamController<NexusQEvent>.broadcast();
  final _conn = StreamController<bool>.broadcast();

  void echo(int volume, {bool muted = false}) => _events.add(
    NexusQEvent('volumeChanged', {'volume': volume, 'muted': muted}),
  );

  @override
  Future<Map<String, dynamic>> call(
    String m, [
    Map<String, dynamic>? p,
  ]) async => {};
  @override
  Stream<NexusQEvent> get events => _events.stream;
  @override
  Stream<bool> get connection => _conn.stream;
  @override
  bool get needsSupervision => false;
  @override
  Future<void> connect() async {}
  @override
  Future<void> close() async {
    await _events.close();
    await _conn.close();
  }

  @override
  void disconnect() {}
  @override
  void notify(String m, [Map<String, dynamic>? p]) {
    if (m == 'setVolume') sent.add(p!['volume'] as int);
  }
}

Future<void> settle() => Future<void>.delayed(Duration.zero);

(DeviceController, FakeBridge) controller() {
  final bridge = FakeBridge();
  final c = DeviceController(bridge)
    ..volumeSendGap = const Duration(milliseconds: 60)
    ..volumeSettle = const Duration(milliseconds: 200);
  c.start();
  return (c, bridge);
}

void main() {
  test('echoes of earlier steps never move the thumb mid-drag', () async {
    final (c, bridge) = controller();
    c.beginVolumeDrag();
    c.setVolume(30);
    c.setVolume(40);
    bridge.echo(30); // the Q's answer to the first step, late
    await settle();
    expect(c.state.volume, 40);
    c.dispose();
  });

  test('mute from an event still applies during a drag', () async {
    final (c, bridge) = controller();
    c.beginVolumeDrag();
    c.setVolume(40);
    bridge.echo(12, muted: true); // muted on the dome meanwhile
    await settle();
    expect(c.state.volume, 40);
    expect(c.state.muted, isTrue);
    c.dispose();
  });

  test('a fast drag is throttled and the release is sent at once', () async {
    final (c, bridge) = controller();
    c.beginVolumeDrag();
    for (var v = 10; v <= 40; v++) {
      c.setVolume(v); // all within one gap
    }
    expect(bridge.sent, [10]);
    c.commitVolume(40);
    expect(bridge.sent, [10, 40]);
    await Future<void>.delayed(const Duration(milliseconds: 100));
    expect(bridge.sent, [10, 40]); // the throttle's timer died with the send
    c.dispose();
  });

  test('a paused drag still sends its newest step after the gap', () async {
    final (c, bridge) = controller();
    c.beginVolumeDrag();
    c.setVolume(10);
    c.setVolume(15);
    c.setVolume(20);
    await Future<void>.delayed(const Duration(milliseconds: 100));
    expect(bridge.sent, [10, 20]);
    c.dispose();
  });

  test(
    'after release a stale echo waits; the confirmation ends the hold',
    () async {
      final (c, bridge) = controller();
      c.beginVolumeDrag();
      c.setVolume(20);
      c.commitVolume(50);
      bridge.echo(20); // an answer from mid-drag, still on its way
      await settle();
      expect(c.state.volume, 50);
      bridge.echo(50); // the Q confirms
      await settle();
      bridge.echo(33); // the dome knob, now the Q leads again
      await settle();
      expect(c.state.volume, 33);
      c.dispose();
    },
  );

  test('the Q leads again once the settle time has passed', () async {
    final (c, bridge) = controller();
    c.beginVolumeDrag();
    c.setVolume(20);
    c.commitVolume(50);
    await Future<void>.delayed(const Duration(milliseconds: 250));
    bridge.echo(44); // the Q never confirmed 50; its level wins
    await settle();
    expect(c.state.volume, 44);
    c.dispose();
  });

  test('a level held back is applied when the hold runs out', () async {
    final (c, bridge) = controller();
    c.beginVolumeDrag();
    c.setVolume(20);
    c.commitVolume(50);
    bridge.echo(37); // the knob, just after the release; the Q never says 50
    await settle();
    expect(c.state.volume, 50);
    await Future<void>.delayed(const Duration(milliseconds: 250));
    expect(c.state.volume, 37); // no further event needed
    c.dispose();
  });

  test('a drag that never reports its end still lets go', () async {
    final (c, bridge) = controller();
    c.beginVolumeDrag();
    c.setVolume(20); // then the slider is torn down: no commitVolume
    await Future<void>.delayed(const Duration(milliseconds: 250));
    bridge.echo(31);
    await settle();
    expect(c.state.volume, 31);
    c.dispose();
  });

  test('with no drag the Q leads at once', () async {
    final (c, bridge) = controller();
    bridge.echo(27);
    await settle();
    expect(c.state.volume, 27);
    c.dispose();
  });
}
