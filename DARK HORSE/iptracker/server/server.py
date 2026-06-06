#!/usr/bin/env python3
"""
IPTracker Server
Receives IP reports from clients, tracks changes, displays dashboard.
Runs on Windows and Termux (Android).
"""

import json
import os
import sys
import time
import socket
import threading
import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# ── Config ────────────────────────────────────────────────────────────────────
PORT        = 5555
DATA_FILE   = os.path.join(os.path.dirname(__file__), "clients.json")
LOG_FILE    = os.path.join(os.path.dirname(__file__), "iptracker.log")
HEARTBEAT_TIMEOUT = 300  # seconds before client is marked stale

# ── Storage ───────────────────────────────────────────────────────────────────
lock = threading.Lock()

def load_clients():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_clients(clients):
    with open(DATA_FILE, "w") as f:
        json.dump(clients, f, indent=2)

def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass

# ── Notification ──────────────────────────────────────────────────────────────
def notify(title, message):
    """Cross-platform desktop notification."""
    try:
        if sys.platform == "win32":
            # Windows toast via PowerShell
            ps = (
                f'Add-Type -AssemblyName System.Windows.Forms;'
                f'$n = New-Object System.Windows.Forms.NotifyIcon;'
                f'$n.Icon = [System.Drawing.SystemIcons]::Information;'
                f'$n.Visible = $true;'
                f'$n.ShowBalloonTip(5000, "{title}", "{message}", '
                f'[System.Windows.Forms.ToolTipIcon]::Info);'
                f'Start-Sleep -s 6; $n.Dispose()'
            )
            os.popen(f'powershell -WindowStyle Hidden -Command "{ps}"')
        elif os.path.exists("/data/data/com.termux"):
            # Termux
            os.system(f'termux-notification --title "{title}" --content "{message}" 2>/dev/null')
        else:
            # Linux desktop
            os.system(f'notify-send "{title}" "{message}" 2>/dev/null')
    except Exception:
        pass

# ── HTML Dashboard ────────────────────────────────────────────────────────────
def render_dashboard(clients):
    now = time.time()
    rows = ""
    for name, info in sorted(clients.items()):
        age = now - info.get("last_seen", 0)
        status = "🟢 Online" if age < HEARTBEAT_TIMEOUT else "🔴 Stale"
        changed = info.get("last_changed", info.get("first_seen", "—"))
        history = info.get("history", [])
        history_html = "".join(
            f'<li><code>{h["ip"]}</code> <span class="ts">{h["time"]}</span></li>'
            for h in reversed(history[-5:])
        )
        rows += f"""
        <div class="card">
          <div class="card-header">
            <span class="client-name">{name}</span>
            <span class="status">{status}</span>
          </div>
          <div class="card-body">
            <div class="current-ip">
              <label>Current IP</label>
              <code>{info.get("ip","—")}</code>
            </div>
            <div class="meta">
              <span>First seen: {info.get("first_seen","—")}</span>
              <span>Last change: {changed}</span>
              <span>Last ping: {datetime.datetime.fromtimestamp(info.get("last_seen",0)).strftime("%H:%M:%S") if info.get("last_seen") else "—"}</span>
            </div>
            <div class="history">
              <label>Recent IP History</label>
              <ul>{history_html or "<li>No history yet</li>"}</ul>
            </div>
          </div>
        </div>"""

    if not rows:
        rows = '<p class="empty">No clients have reported in yet.</p>'

    server_ip = get_local_ip()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="10">
<title>IPTracker Dashboard</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Courier New', monospace; background: #0d0d0d; color: #e0e0e0; min-height: 100vh; padding: 24px; }}
  h1 {{ color: #00ff88; font-size: 1.6rem; margin-bottom: 4px; letter-spacing: 2px; }}
  .server-info {{ color: #666; font-size: 0.8rem; margin-bottom: 24px; }}
  .server-info code {{ color: #00aaff; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px; }}
  .card {{ background: #161616; border: 1px solid #2a2a2a; border-radius: 8px; overflow: hidden; }}
  .card-header {{ display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #1a1a1a; border-bottom: 1px solid #2a2a2a; }}
  .client-name {{ font-size: 1rem; font-weight: bold; color: #fff; }}
  .status {{ font-size: 0.78rem; }}
  .card-body {{ padding: 16px; }}
  .current-ip {{ margin-bottom: 12px; }}
  .current-ip label {{ display: block; font-size: 0.7rem; color: #666; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 4px; }}
  .current-ip code {{ font-size: 1.3rem; color: #00ff88; }}
  .meta {{ font-size: 0.72rem; color: #555; display: flex; flex-direction: column; gap: 2px; margin-bottom: 12px; }}
  .history label {{ display: block; font-size: 0.7rem; color: #666; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 6px; }}
  .history ul {{ list-style: none; }}
  .history li {{ display: flex; justify-content: space-between; font-size: 0.8rem; padding: 4px 0; border-bottom: 1px solid #1f1f1f; }}
  .history li code {{ color: #aaa; }}
  .ts {{ color: #444; font-size: 0.7rem; }}
  .empty {{ color: #444; text-align: center; padding: 40px; }}
  .footer {{ margin-top: 24px; font-size: 0.7rem; color: #333; text-align: center; }}
</style>
</head>
<body>
<h1>⬡ IPTRACKER</h1>
<div class="server-info">Server running on <code>{server_ip}:{PORT}</code> · Auto-refreshes every 10s</div>
<div class="grid">{rows}</div>
<div class="footer">IPTracker · {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>
</body>
</html>"""

# ── Helpers ───────────────────────────────────────────────────────────────────
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ── Request Handler ───────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress default HTTP logs

    def send_json(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)

        # Dashboard
        if parsed.path in ("/", "/dashboard"):
            with lock:
                clients = load_clients()
            html = render_dashboard(clients).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)

        # List all clients as JSON
        elif parsed.path == "/clients":
            with lock:
                clients = load_clients()
            self.send_json(200, clients)

        # Ping / health check
        elif parsed.path == "/ping":
            self.send_json(200, {"status": "ok", "server_ip": get_local_ip(), "time": now_str()})

        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)

        # Client reports its IP
        if parsed.path == "/report":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                data = json.loads(body)
                name = str(data.get("name", "unknown")).strip()
                ip   = str(data.get("ip", "")).strip()
                if not name or not ip:
                    self.send_json(400, {"error": "name and ip required"})
                    return

                with lock:
                    clients = load_clients()
                    old_ip = clients.get(name, {}).get("ip")
                    ts = now_str()

                    if name not in clients:
                        clients[name] = {
                            "ip": ip,
                            "first_seen": ts,
                            "last_seen": time.time(),
                            "last_changed": ts,
                            "history": [{"ip": ip, "time": ts}]
                        }
                        log(f"NEW CLIENT  [{name}] → {ip}")
                        notify("IPTracker: New Client", f"{name} connected from {ip}")
                    else:
                        clients[name]["last_seen"] = time.time()
                        if ip != old_ip:
                            clients[name]["ip"] = ip
                            clients[name]["last_changed"] = ts
                            history = clients[name].get("history", [])
                            history.append({"ip": ip, "time": ts})
                            clients[name]["history"] = history[-50:]  # keep last 50
                            log(f"IP CHANGED  [{name}] {old_ip} → {ip}")
                            notify("IPTracker: IP Changed", f"{name}: {old_ip} → {ip}")
                        else:
                            log(f"HEARTBEAT   [{name}] {ip}")

                    save_clients(clients)

                self.send_json(200, {"status": "ok", "recorded": ip})

            except Exception as e:
                self.send_json(400, {"error": str(e)})

        else:
            self.send_json(404, {"error": "not found"})

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    local_ip = get_local_ip()
    log(f"IPTracker Server starting on {local_ip}:{PORT}")
    log(f"Dashboard → http://{local_ip}:{PORT}/")
    log(f"Data file → {DATA_FILE}")

    server = HTTPServer(("0.0.0.0", PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("Server stopped.")

if __name__ == "__main__":
    main()
