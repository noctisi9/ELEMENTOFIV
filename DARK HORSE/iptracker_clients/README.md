# IPTracker Clients — Silent Edition

All clients are fully silent after installation. No UI, no tray icon, no notifications.
They start on boot, detect IP changes automatically, and report to the server.

---

## Android / iOS — Flutter App

### Build Requirements
- Flutter SDK 3.x
- Android Studio (for Android) or Xcode (for iOS)

### Build Steps

```bash
cd flutter_app/
flutter pub get
flutter build apk --release          # Android
flutter build ios --release          # iOS (requires Mac + Xcode)
```

### Install on Device

**Android:**
```bash
flutter install   # or sideload the APK from build/app/outputs/flutter-apk/
```

**iOS:**
Use Xcode to archive and deploy (TestFlight or direct device install with developer cert).

### First Launch (One-Time Setup)

1. Open the app — a minimal setup screen appears
2. Enter:
   - **Server IP** — IP of the machine running `server.py`
   - **Server Port** — default `5555`
   - **Device Name** — how this device appears on the dashboard
3. Tap **INSTALL & VANISH**

The app tests the connection, saves config, starts the background service,
**hides its launcher icon**, and closes. It is now completely invisible.

### After Setup — What Happens

| Event | Behavior |
|---|---|
| Open app again | Nothing — icon is gone on Android |
| Device restarts | Service auto-starts silently |
| IP changes | Reported to server immediately |
| Every 60s | Heartbeat sent to server |
| App killed by OS | Service restarts automatically |

> **iOS Note:** iOS cannot fully hide app icons. The icon remains but the app closes
> instantly on open. Background execution is best-effort — iOS may throttle it.
> Android is fully silent and reliable.

---

## Windows — PowerShell Client

### First Install (run once)

Open PowerShell as Administrator:

```powershell
Set-ExecutionPolicy Bypass -Scope Process
.\client_windows.ps1 -Install -ServerIP 192.168.1.10
```

Optional parameters:
```powershell
-ServerPort 5555          # default: 5555
-ClientName "my-pc"       # default: computer hostname
-Interval 60              # heartbeat seconds, default: 60
```

This will:
- Save config to `%APPDATA%\IPTracker\config.json`
- Register a **hidden** Task Scheduler entry (`IPTrackerClient`) that runs at logon
- Start the client immediately in the background

The PowerShell window closes. Nothing is visible. It runs silently forever.

### Check if Running

```powershell
Get-ScheduledTask -TaskName IPTrackerClient
```

Or view the log:
```powershell
cat "$env:APPDATA\IPTracker\client.log"
```

### Remove

```powershell
.\client_windows.ps1 -Uninstall
```

---

## Linux — Bash Client

### First Install

```bash
chmod +x client_linux.sh
./client_linux.sh --install --server-ip 192.168.1.10
```

Optional:
```bash
--server-port 5555
--name "my-linux-box"
--interval 60
```

This will:
- Save config to `~/.config/iptracker/config`
- Install a **systemd user service** that starts on boot
- Enable lingering (runs even when not logged in)
- Start immediately in the background

Terminal returns to prompt. Nothing else is visible.

### Check Status / Log

```bash
systemctl --user status iptracker-client
tail -f ~/.config/iptracker/client.log
```

### Remove

```bash
./client_linux.sh --uninstall
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Android icon not disappearing | Grant "Display over other apps" permission; some OEMs (MIUI, OneUI) need manual permission |
| iOS not reporting reliably | iOS background fetch is throttled by Apple — this is expected |
| Windows task not starting | Run PowerShell as Administrator when installing |
| Linux service not surviving reboot | Check `loginctl enable-linger $USER` ran successfully |
| Cannot reach server | Ensure port 5555 is open on server firewall; check server is running |

---

## Files

```
iptracker_clients/
├── flutter_app/              ← Android + iOS app
│   ├── lib/
│   │   ├── main.dart         ← Setup UI (vanishes after first run)
│   │   └── background_service.dart  ← Silent IP reporter
│   ├── android/
│   │   └── app/src/main/
│   │       ├── AndroidManifest.xml  ← Permissions + boot receiver
│   │       ├── kotlin/.../MainActivity.kt  ← Icon hider
│   │       └── res/values/styles.xml       ← Transparent theme
│   ├── ios/Runner/Info.plist ← Background modes
│   └── pubspec.yaml
│
├── windows/
│   └── client_windows.ps1   ← Silent PowerShell client
│
└── linux/
    └── client_linux.sh      ← Silent Bash client
```
