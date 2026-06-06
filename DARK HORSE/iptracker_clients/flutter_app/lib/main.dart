import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'background_service.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  final configured = prefs.getBool('configured') ?? false;

  // If already configured, start service immediately and close UI
  if (configured) {
    await IPTrackerService.initialize();
    await IPTrackerService.start();
    // Close the app UI — service runs headlessly
    SystemNavigator.pop();
    return;
  }

  runApp(const SetupApp());
}

class SetupApp extends StatelessWidget {
  const SetupApp({super.key});
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Setup',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(),
      home: const SetupScreen(),
    );
  }
}

class SetupScreen extends StatefulWidget {
  const SetupScreen({super.key});
  @override
  State<SetupScreen> createState() => _SetupScreenState();
}

class _SetupScreenState extends State<SetupScreen> {
  final _ipController   = TextEditingController();
  final _portController = TextEditingController(text: '5555');
  final _nameController = TextEditingController();
  bool _loading = false;
  String _status = '';

  @override
  void initState() {
    super.initState();
    _loadDefaults();
  }

  Future<void> _loadDefaults() async {
    final info = await _getDeviceName();
    _nameController.text = info;
  }

  Future<String> _getDeviceName() async {
    try {
      return Platform.localHostname;
    } catch (_) {
      return 'android-device';
    }
  }

  Future<void> _install() async {
    final serverIp = _ipController.text.trim();
    final port     = _portController.text.trim();
    final name     = _nameController.text.trim();

    if (serverIp.isEmpty || name.isEmpty) {
      setState(() => _status = 'Please fill in all fields.');
      return;
    }

    setState(() { _loading = true; _status = 'Testing connection...'; });

    // Test connection
    try {
      final uri = Uri.parse('http://$serverIp:$port/ping');
      final client = HttpClient();
      client.connectionTimeout = const Duration(seconds: 8);
      final req = await client.getUrl(uri);
      final resp = await req.close();
      if (resp.statusCode != 200) throw Exception('Bad status');
      client.close();
    } catch (e) {
      setState(() { _loading = false; _status = 'Cannot reach server at $serverIp:$port\nCheck IP and ensure server is running.'; });
      return;
    }

    setState(() => _status = 'Saving config...');

    // Save config
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('server_ip',   serverIp);
    await prefs.setString('server_port', port);
    await prefs.setString('client_name', name);
    await prefs.setBool('configured',    true);

    setState(() => _status = 'Starting background service...');

    // Start background service
    await IPTrackerService.initialize();
    await IPTrackerService.start();

    setState(() => _status = 'Done! Vanishing...');
    await Future.delayed(const Duration(milliseconds: 800));

    // Hide launcher icon (Android only) then close
    if (Platform.isAndroid) {
      const channel = MethodChannel('iptracker/launcher');
      try {
        await channel.invokeMethod('hideLauncherIcon');
      } catch (_) {}
    }

    // Close UI — service keeps running
    SystemNavigator.pop();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0D0D0D),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 32),
              const Text('IPTracker',
                style: TextStyle(
                  fontFamily: 'monospace',
                  fontSize: 28,
                  color: Color(0xFF00FF88),
                  fontWeight: FontWeight.bold,
                  letterSpacing: 4,
                )),
              const SizedBox(height: 4),
              const Text('One-time setup. App vanishes after this.',
                style: TextStyle(color: Color(0xFF666666), fontSize: 13)),
              const SizedBox(height: 48),
              _field('Server IP', _ipController, hint: '192.168.1.10', keyboard: TextInputType.number),
              const SizedBox(height: 16),
              _field('Server Port', _portController, hint: '5555', keyboard: TextInputType.number),
              const SizedBox(height: 16),
              _field('Device Name', _nameController, hint: 'my-phone'),
              const SizedBox(height: 36),
              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: _loading ? null : _install,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF00FF88),
                    foregroundColor: Colors.black,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                  ),
                  child: _loading
                    ? const SizedBox(width: 20, height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2, color: Colors.black))
                    : const Text('INSTALL & VANISH',
                        style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 2, fontSize: 14)),
                ),
              ),
              if (_status.isNotEmpty) ...[
                const SizedBox(height: 20),
                Text(_status, style: const TextStyle(color: Color(0xFF888888), fontSize: 13)),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _field(String label, TextEditingController ctrl, {String? hint, TextInputType? keyboard}) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(color: Color(0xFF666666), fontSize: 12, letterSpacing: 1)),
        const SizedBox(height: 6),
        TextField(
          controller: ctrl,
          keyboardType: keyboard,
          style: const TextStyle(color: Colors.white, fontFamily: 'monospace'),
          decoration: InputDecoration(
            hintText: hint,
            hintStyle: const TextStyle(color: Color(0xFF333333)),
            filled: true,
            fillColor: const Color(0xFF1A1A1A),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(6),
              borderSide: const BorderSide(color: Color(0xFF2A2A2A)),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(6),
              borderSide: const BorderSide(color: Color(0xFF2A2A2A)),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(6),
              borderSide: const BorderSide(color: Color(0xFF00FF88)),
            ),
          ),
        ),
      ],
    );
  }
}
