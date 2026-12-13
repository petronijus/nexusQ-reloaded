import 'package:flutter/material.dart';
import '../protocol/client.dart';
import '../protocol/models.dart';
import '../state/device_controller.dart';
import '../theme/nexusq_theme.dart';

/// Settings > Network (PROTOCOL §7c): switch the Q's Wi-Fi off while it is on
/// a cable, and its Bluetooth off when nothing pairs with it. The cable is
/// shown, not switched: it is the link that makes Wi-Fi off safe.
///
/// The Q itself guards the rules -- Wi-Fi off is refused without the cable,
/// and Wi-Fi comes back by itself when the cable stops carrying the home
/// network -- so this card only says why a switch is disabled.
class NetworkSection extends StatefulWidget {
  const NetworkSection({super.key, required this.controller});
  final DeviceController controller;

  @override
  State<NetworkSection> createState() => _NetworkSectionState();
}

class _NetworkSectionState extends State<NetworkSection> {
  bool _busyWifi = false;
  bool _busyBt = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    widget.controller.addListener(_changed);
  }

  @override
  void dispose() {
    widget.controller.removeListener(_changed);
    super.dispose();
  }

  void _changed() {
    if (mounted) setState(() {});
  }

  Future<void> _set(bool wifi, bool on) async {
    setState(() {
      if (wifi) {
        _busyWifi = true;
      } else {
        _busyBt = true;
      }
      _error = null;
    });
    try {
      if (wifi) {
        await widget.controller.setWifiEnabled(on);
      } else {
        await widget.controller.setBluetoothEnabled(on);
      }
    } on NexusQError catch (e) {
      setState(
        () => _error = switch (e.code) {
          'conflict' =>
            'Connect the Q to your network with a cable first: '
                'without Wi-Fi it would be unreachable.',
          'unreachable' =>
            'This phone cannot reach the Q over its cable, so Wi-Fi '
                'stays on. Is the cable on the same network as the phone?',
          _ => 'The Q did not take it (${e.message}).',
        },
      );
    } catch (e) {
      setState(() => _error = 'Something went wrong. Try again.');
    } finally {
      if (mounted) {
        setState(() {
          if (wifi) {
            _busyWifi = false;
          } else {
            _busyBt = false;
          }
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final n = widget.controller.network;
    if (n == null) return const SizedBox.shrink();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Card(
          color: NexusQColors.surface,
          child: Column(
            children: [
              _ethernet(n),
              const Divider(height: 1, color: NexusQColors.dim),
              SwitchListTile(
                key: const Key('network-wifi'),
                value: n.wifiEnabled,
                // Off needs the cable; on is always allowed.
                onChanged: _busyWifi || (n.wifiEnabled && !n.ethLan)
                    ? null
                    : (v) => _set(true, v),
                secondary: Icon(
                  n.wifiEnabled ? Icons.wifi : Icons.wifi_off,
                  color: n.wifiEnabled ? NexusQColors.accent : NexusQColors.dim,
                ),
                title: const Text(
                  'Wi-Fi',
                  style: TextStyle(color: NexusQColors.white),
                ),
                subtitle: Text(
                  _wifiLine(n),
                  style: const TextStyle(color: NexusQColors.dim, fontSize: 12),
                ),
              ),
              const Divider(height: 1, color: NexusQColors.dim),
              SwitchListTile(
                key: const Key('network-bluetooth'),
                value: n.btEnabled,
                onChanged: _busyBt || !n.btAvailable
                    ? null
                    : (v) => _set(false, v),
                secondary: Icon(
                  n.btEnabled ? Icons.bluetooth : Icons.bluetooth_disabled,
                  color: n.btEnabled ? NexusQColors.accent : NexusQColors.dim,
                ),
                title: const Text(
                  'Bluetooth',
                  style: TextStyle(color: NexusQColors.white),
                ),
                subtitle: Text(
                  !n.btAvailable
                      ? 'The Bluetooth adapter is not up.'
                      : n.btEnabled
                      ? 'Phones and remotes can pair and play.'
                      : 'Off: nothing can pair or play over Bluetooth. A '
                            'Bluetooth setup you start still turns it on for '
                            'as long as the setup runs.',
                  style: const TextStyle(color: NexusQColors.dim, fontSize: 12),
                ),
              ),
            ],
          ),
        ),
        if (_error != null)
          Padding(
            padding: const EdgeInsets.fromLTRB(4, 6, 4, 0),
            child: Text(
              _error!,
              style: const TextStyle(color: Colors.orangeAccent, fontSize: 12),
            ),
          ),
      ],
    );
  }

  Widget _ethernet(NetworkState n) => ListTile(
    key: const Key('network-ethernet'),
    leading: Icon(
      Icons.settings_ethernet,
      color: n.ethLan ? NexusQColors.accent : NexusQColors.dim,
    ),
    title: const Text('Ethernet', style: TextStyle(color: NexusQColors.white)),
    subtitle: Text(
      n.ethLan
          ? 'Connected · ${n.ethIp}'
          : n.ethLink
          ? 'Cable in, but not on your home network'
          : 'No cable',
      style: const TextStyle(color: NexusQColors.dim, fontSize: 12),
    ),
  );

  String _wifiLine(NetworkState n) {
    if (n.wifiFallback) {
      return 'Back on by itself: the cable stopped reaching your network. '
          'It goes off again a minute after the cable is back.';
    }
    if (!n.wifiEnabled) {
      return 'Off · the Q is on the cable only. Unplug the cable and Wi-Fi '
          'comes back by itself within about 3 minutes.';
    }
    final joined = n.ssid != null
        ? '${n.ssid}${n.wifiSignal != null ? ' · ${n.wifiSignal}%' : ''}'
        : 'Not joined to a network';
    return n.ethLan
        ? joined
        : '$joined\nTo switch it off, connect the cable first.';
  }
}
