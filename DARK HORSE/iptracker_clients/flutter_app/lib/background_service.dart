import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter_background_service/flutter_background_service.dart';
import 'package:shared_preferences/shared_preferences.dart';

class IPTrackerService {
  static const int _intervalSeconds = 60;

  static Future<void> initialize() async {
    final service = FlutterBackgroundService();
    await service.configure(
      // ── Android ── runs as a foreground service but with no visible notification
      androidConfiguration: AndroidConfiguration(
        onStart: _onStart,
        autoStart: true,          // restart after reboot
        isForegroundMode: true,   // required for reliability on Android 8+
        // We set the notification to be invisible by using a transparent icon
        // and empty strings — effectively silent
        notificationChannelId: 'iptracker_silent',
        initialNotificationTitle: '',
        initialNotificationContent: '',
        foregroundServiceNotificationId: 888,
        autoStartOnBoot: true,
      ),
      // ── iOS ── background fetch mode (best-effort, Apple limits this)
      iosConfiguration: IosConfiguration(
        autoStart: true,
        onForeground: _onStart,
        onBackground: _onIosBackground,
      ),
    );
  }

  static Future<void> start() async {
    final service = FlutterBackgroundService();
    final running = await service.isRunning();
    if (!running) {
      await service.startService();
    }
  }

  /// iOS background handler — called by iOS periodically
  @pragma('vm:entry-point')
  static Future<bool> _onIosBackground(ServiceInstance service) async {
    await _reportCurrentIP();
    return true;
  }

  /// Main background loop — Android foreground service
  @pragma('vm:entry-point')
  static void _onStart(ServiceInstance service) async {
    String? lastIp;
    int lastSent = 0;

    // Report immediately on start
    lastIp = await _reportCurrentIP();
    lastSent = _nowSec();

    // Poll every 10 seconds, report on change or interval
    Timer.periodic(const Duration(seconds: 10), (_) async {
      final ip = await _getLocalIP();
      final now = _nowSec();
      final changed  = ip != null && ip != lastIp;
      final due      = (now - lastSent) >= _intervalSeconds;

      if (ip != null && (changed || due)) {
        final ok = await _sendIP(ip);
        if (ok) {
          lastIp   = ip;
          lastSent = now;
        }
      }
    });
  }

  static int _nowSec() => DateTime.now().millisecondsSinceEpoch ~/ 1000;

  /// Get the device's outbound-facing local IP
  static Future<String?> _getLocalIP() async {
    try {
      final interfaces = await NetworkInterface.list(
        type: InternetAddressType.IPv4,
        includeLinkLocal: false,
      );
      for (final iface in interfaces) {
        for (final addr in iface.addresses) {
          final ip = addr.address;
          if (!ip.startsWith('127.') && !ip.startsWith('169.254.')) {
            return ip;
          }
        }
      }
    } catch (_) {}
    return null;
  }

  /// Load config, get IP, send to server. Returns reported IP or null.
  static Future<String?> _reportCurrentIP() async {
    final ip = await _getLocalIP();
    if (ip == null) return null;
    final ok = await _sendIP(ip);
    return ok ? ip : null;
  }

  static Future<bool> _sendIP(String ip) async {
    try {
      final prefs      = await SharedPreferences.getInstance();
      final serverIp   = prefs.getString('server_ip')   ?? '';
      final serverPort = prefs.getString('server_port')  ?? '5555';
      final name       = prefs.getString('client_name')  ?? 'unknown';

      if (serverIp.isEmpty) return false;

      final uri = Uri.parse('http://$serverIp:$serverPort/report');
      final client = HttpClient();
      client.connectionTimeout = const Duration(seconds: 10);

      final req = await client.postUrl(uri);
      req.headers.set('Content-Type', 'application/json');
      final body = jsonEncode({'name': name, 'ip': ip});
      req.write(body);
      final resp = await req.close();
      await resp.drain();
      client.close();
      return resp.statusCode == 200;
    } catch (_) {
      return false;
    }
  }
}
