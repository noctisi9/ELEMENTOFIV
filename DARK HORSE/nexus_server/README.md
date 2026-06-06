# NEXUS — IP Tracker Server

Two interfaces, one engine:
- **Windows** → Electron GUI (modern dark SaaS dashboard)
- **Termux**  → Rich terminal dashboard with ASCII banner

---

## Architecture

```
server_core.py          ← Shared engine (HTTP API, storage, notifications)
    ├── nexus_termux.py ← Termux terminal UI  (runs server_core internally)
    └── electron/       ← Windows Electron GUI (spawns server_core internally)
        └── src/index.html  ← Dashboard frontend
```

Clients connect to port **5555** (configurable).  
The Electron GUI connects to port **5556** (localhost only).

---

## Windows — Electron GUI

### Requirements
- Node.js 18+ (https://nodejs.org)
- Python 3.8+ in PATH

### Install & Run

```cmd
cd electron\
npm install
npm start
```

### Build a standalone .exe installer

```cmd
npm run build
```
Output: `electron\dist\NEXUS Setup.exe`

### What you get
- Frameless modern dark window (minimize to tray on close)
- System tray icon — click to show/hide
- Live dashboard: all clients, status, IPs
- One-click ping any client
- IP history per client (last 100 changes)
- Server logs viewer
- Update server port/name → clients auto-switch within 60s
- Delete stale clients

---

## Termux — Terminal Dashboard

### Requirements

```bash
pkg install python curl
pip install rich --break-system-packages
```

### Run

```bash
python3 nexus_termux.py
```

### Auto-start on Termux boot (requires Termux:Boot from F-Droid)

```bash
mkdir -p ~/.termux/boot
echo 'python3 ~/nexus_server/nexus_termux.py >> ~/nexus_server/nexus.log 2>&1' > ~/.termux/boot/nexus.sh
chmod +x ~/.termux/boot/nexus.sh
```

### Controls (press key + Enter)

| Key | Action |
|-----|--------|
| R   | Refresh |
| H   | View IP history for a client |
| P   | Ping a client |
| U   | Update server port / name |
| D   | Delete a client |
| Q   | Quit |

---

## API Reference

Both servers expose the same endpoints:

| Method | Path            | Description                        |
|--------|-----------------|------------------------------------|
| GET    | `/ping`         | Health check + server IP           |
| GET    | `/clients`      | All clients with status            |
| GET    | `/config`       | Config clients poll to auto-switch |
| GET    | `/log`          | Recent log lines (JSON)            |
| POST   | `/report`       | Client reports IP                  |
| POST   | `/ping-client`  | ICMP ping a client's IP            |
| POST   | `/update-config`| Update port/name, clients auto-pick up |
| POST   | `/delete-client`| Remove a client record             |

---

## Files

```
nexus_server/
├── server_core.py        ← Shared HTTP engine
├── nexus_termux.py       ← Termux terminal dashboard
├── clients.json          ← Auto-created: client data
├── server_config.json    ← Auto-created: server config
├── nexus.log             ← Auto-created: logs
└── electron/
    ├── main.js           ← Electron main process
    ├── preload.js        ← IPC bridge
    ├── package.json      ← npm config / build config
    ├── assets/
    │   ├── icon.png      ← App icon (add your own 256x256)
    │   └── tray.png      ← Tray icon (add your own 16x16)
    └── src/
        └── index.html    ← Full dashboard UI
```

> **Icon note**: Add `assets/icon.png` (256×256) and `assets/tray.png` (16×16)
> before building. Without them Electron uses a default icon.

---

## Client Auto-Switch (Server IP Change)

When your server's IP changes (different network, new router, etc.):

1. Open NEXUS dashboard → sidebar → **Update Server IP**
2. Change the port if needed → **Apply & Push**
3. All clients poll `/config` every 60 seconds and automatically reconnect

No reinstall, no reconfiguration on the client side.
