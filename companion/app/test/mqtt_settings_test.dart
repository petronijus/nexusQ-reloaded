// The MQTT dialog's validation (GitHub issue #7): only the broker host is
// required; a broker that allows anonymous clients needs no credentials, and
// a password without a user name is not a valid MQTT 3.1.1 login.
import 'package:flutter_test/flutter_test.dart';
import 'package:nexusq_companion/mqtt/mqtt_settings.dart';

MqttSettings _s({String host = 'h', String user = '', String pass = ''}) =>
    MqttSettings(host: host, username: user, password: pass);

void main() {
  test('anonymous is complete', () {
    expect(_s().isComplete, isTrue);
    expect(_s().isAnonymous, isTrue);
  });

  test('user and password is complete', () {
    final s = _s(user: 'u', pass: 'p');
    expect(s.isComplete, isTrue);
    expect(s.isAnonymous, isFalse);
  });

  test('a user without a password is complete', () {
    expect(_s(user: 'u').isComplete, isTrue);
  });

  test('a password without a user is not', () {
    expect(_s(pass: 'p').isComplete, isFalse);
  });

  test('no host is not', () {
    expect(_s(host: '', user: 'u', pass: 'p').isComplete, isFalse);
  });
}
