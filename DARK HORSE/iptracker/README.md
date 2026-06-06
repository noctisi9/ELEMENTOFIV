# IPTracker

Track the IP addresses of all your devices in real time. Clients report their IP to the server on startup, on change, and on a heartbeat schedule. The server displays a live dashboard and notifies you when any IP changes.

---

## Architecture

```
[ Client: Windows / Linux / Termux ]
         │  POST /report  (name + ip)
         ▼
[ Server: Windows / Termux ]
         │  Stores, notifies, displays
         ▼
[ Dashboard: http://SERVER_IP:5555/ ]
```

---

## Quick Start

### Step 1 — Run the Server

**Windows:**
```
cd server\
python server.py
```
To auto-start on boot, run as Administrator:
```
install_server_windows.bat
```

**Termux (Android):**
```bash
pkg install python curl
cd server/
python server.py
```
To auto-start on Termux boot (requires Termux:Boot from F-Droid):
```bash
mkdir -p ~/.termux/boot
echo 'python ~/iptracker/server/server.py >> ~/iptracker/server/server.log 2>&1 &' > ~/.termux/boot/iptracker_server.sh
chmod +x ~/.termux/boot/iptracker_server.sh
```

Open the dashboard at: `http://<server-ip>:5555/`

---

### Step 2 — Configure Clients

In each client file, set:
```
SERVER_IP = "192.168.x.x"   ← IP of the machine running server.py
```

You can find the server's IP printed when you start server.py, or check the dashboard URL.

---

### Step 3 — Run Clients

#### Windows Client
```
cd client\windows\
```
Edit `client_windows.py` → set `SERVER_IP`

Run once:
```
python client_windows.py
```

Install auto-start (run as Administrator):
```
install_windows.bat
```
or:
```
python client_windows.py --install
```

#### Linux Client
```
cd client/linux_termux/
chmod +x client.sh
```
Edit `client.sh` → set `SERVER_IP`

Run:
```
./client.sh
```

Install auto-start via systemd:
```
./client.sh --install
```

#### Termux (Android) Client
Same as Linux client. Termux:Boot is used for auto-start.
```
./client.sh --install
```
> Requires [Termux:Boot](https://f-droid.org/en/packages/com.termux.boot/) installed and battery optimization disabled for Termux.

---

## API Reference

| Method | Endpoint    | Description                          |
|--------|-------------|--------------------------------------|
| GET    | `/`         | HTML dashboard                       |
| GET    | `/clients`  | All clients as JSON                  |
| GET    | `/ping`     | Health check + server IP             |
| POST   | `/report`   | Client reports IP                    |

### POST /report payload
```json
{
  "name": "my-laptop",
  "ip": "192.168.1.42"
}
```

---

## Files

```
iptracker/
├── server/
│   ├── server.py                  ← Server (Windows + Termux)
│   ├── install_server_windows.bat ← Windows auto-start installer
│   ├── clients.json               ← Auto-created: stored client data
│   └── iptracker.log              ← Auto-created: server log
│
└── client/
    ├── windows/
    │   ├── client_windows.py      ← Windows client
    │   ├── install_windows.bat    ← Windows auto-start installer
    │   └── client.log             ← Auto-created: client log
    │
    └── linux_termux/
        ├── client.sh              ← Linux + Termux client (Bash)
        └── client.log             ← Auto-created: client log
```

---

## Notes

- **No internet required** — everything is local network (LAN/hotspot)
- **Works across network changes** — client detects IP changes and re-reports automatically
- **Survives reboots** — auto-start installers handle this per platform
- **No dependencies** — server uses Python stdlib only; clients need `curl` and `python3`
- **Port** — default is `5555`. Change `PORT` in `server.py` and `SERVER_PORT` in clients if needed
- **Firewall** — make sure port 5555 is allowed inbound on the server machine
