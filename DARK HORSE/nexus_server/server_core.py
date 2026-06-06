#!/usr/bin/env python3
"""
NEXUS Server Core
Shared engine used by both the Electron GUI and Termux terminal interface.
Exposes an HTTP API for clients AND a local control API for the GUI.
"""

import json, os, sys, time, socket, threading, datetime, subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_FILE  = os.path.join(BASE_DIR, "clients.json")
LOG_FILE   = os.path.join(BASE_DIR, "nexus.log")
CFG_FILE   = os.path.join(BASE_DIR, "server_config.json")

# ── Defaults ──────────────────────────────────────────────────────────────────
DEFAULT_CFG = {
    "client_port": 5555,   # port clients connect to
    "gui_port":    5556,   # port GUI/dashboard connects to
    "server_name": "NEXUS"
}
STALE_TIMEOUT = 300  # seconds

# ── Thread-safe storage ───────────────────────────────────────────────────────
_lock         = threading.Lock()
_event_hooks  = []   # callbacks for GUI updates

def hook(fn):
    _event_hooks.append(fn)

def _emit(event, data):
    for fn in _event_hooks:
        try: fn(event, data)
        except Exception: pass

# ── Config ────────────────────────────────────────────────────────────────────
def load_cfg():
    if os.path.exists(CFG_FILE):
        try:
            with open(CFG_FILE) as f:
                return {**DEFAULT_CFG, **json.load(f)}
        except Exception: pass
    return dict(DEFAULT_CFG)

def save_cfg(cfg):
    with open(CFG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

# ── Clients DB ────────────────────────────────────────────────────────────────
def load_clients():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f:
                return json.load(f)
        except Exception: pass
    return {}

def save_clients(clients):
    with open(DATA_FILE, "w") as f:
        json.dump(clients, f, indent=2)

# ── Logging ───────────────────────────────────────────────────────────────────
def log(msg, level="INFO"):
    ts   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [{level}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except Exception: pass
    _emit("log", {"ts": ts, "level": level, "msg": msg})

# ── Helpers ───────────────────────────────────────────────────────────────────
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]; s.close(); return ip
    except Exception: return "127.0.0.1"

def now_str(): return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def now_ts():  return time.time()

def client_status(info):
    age = now_ts() - info.get("last_seen", 0)
    if age < 60:            return "online"
    if age < STALE_TIMEOUT: return "idle"
    return "offline"

# ── Notification ──────────────────────────────────────────────────────────────
def notify(title, msg):
    try:
        if sys.platform == "win32":
            ps = (f'Add-Type -AssemblyName System.Windows.Forms;'
                  f'$n=New-Object System.Windows.Forms.NotifyIcon;'
                  f'$n.Icon=[System.Drawing.SystemIcons]::Information;'
                  f'$n.Visible=$true;'
                  f'$n.ShowBalloonTip(4000,"{title}","{msg}",'
                  f'[System.Windows.Forms.ToolTipIcon]::Info);'
                  f'Start-Sleep 5;$n.Dispose()')
            subprocess.Popen(["powershell","-WindowStyle","Hidden","-Command",ps])
        elif os.path.exists("/data/data/com.termux"):
            os.system(f'termux-notification --title "{title}" --content "{msg}" 2>/dev/null')
    except Exception: pass

# ── Request handler factory ───────────────────────────────────────────────────
def make_handler(cfg_ref):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def send_json(self, code, data):
            body = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin","*")
            self.end_headers()
            self.wfile.write(body)

        def body(self):
            l = int(self.headers.get("Content-Length",0))
            return json.loads(self.rfile.read(l)) if l else {}

        # ── GET ──────────────────────────────────────────────────────────────
        def do_GET(self):
            p = urlparse(self.path).path

            if p == "/ping":
                self.send_json(200, {
                    "status": "ok",
                    "server_ip": get_local_ip(),
                    "time": now_str(),
                    "name": cfg_ref[0].get("server_name","NEXUS")
                })

            elif p == "/clients":
                with _lock:
                    clients = load_clients()
                out = {}
                for n, info in clients.items():
                    out[n] = {**info, "status": client_status(info)}
                self.send_json(200, out)

            elif p == "/config":
                # Clients poll this to get the latest server IP
                self.send_json(200, {
                    "server_ip":   get_local_ip(),
                    "client_port": cfg_ref[0]["client_port"]
                })

            elif p == "/log":
                try:
                    with open(LOG_FILE) as f:
                        lines = f.readlines()[-200:]
                    self.send_json(200, {"lines": lines})
                except Exception:
                    self.send_json(200, {"lines": []})

            else:
                self.send_json(404, {"error": "not found"})

        # ── POST ─────────────────────────────────────────────────────────────
        def do_POST(self):
            p = urlparse(self.path).path

            # ── Client reports IP ──────────────────────────────────────────
            if p == "/report":
                try:
                    data = self.body()
                    name = str(data.get("name","")).strip()
                    ip   = str(data.get("ip","")).strip()
                    if not name or not ip:
                        return self.send_json(400, {"error":"name+ip required"})

                    with _lock:
                        clients = load_clients()
                        ts = now_str()
                        old_ip = clients.get(name, {}).get("ip")

                        if name not in clients:
                            clients[name] = {
                                "ip": ip, "first_seen": ts,
                                "last_seen": now_ts(), "last_changed": ts,
                                "history": [{"ip": ip, "time": ts}]
                            }
                            log(f"NEW  {name} → {ip}")
                            notify("NEXUS: New Client", f"{name} @ {ip}")
                            _emit("new_client", {"name": name, "ip": ip})
                        else:
                            clients[name]["last_seen"] = now_ts()
                            if ip != old_ip:
                                clients[name]["ip"] = ip
                                clients[name]["last_changed"] = ts
                                h = clients[name].get("history", [])
                                h.append({"ip": ip, "time": ts})
                                clients[name]["history"] = h[-100:]
                                log(f"CHG  {name}: {old_ip} → {ip}")
                                notify("NEXUS: IP Changed", f"{name}: {old_ip}→{ip}")
                                _emit("ip_changed", {"name": name, "old": old_ip, "new": ip})
                            else:
                                log(f"HB   {name} {ip}")
                                _emit("heartbeat", {"name": name, "ip": ip})

                        save_clients(clients)
                    self.send_json(200, {"status":"ok"})
                except Exception as e:
                    self.send_json(400, {"error": str(e)})

            # ── Server config update (GUI calls this to push new server IP) ─
            elif p == "/update-config":
                try:
                    data   = self.body()
                    cfg    = cfg_ref[0]
                    changed = []
                    for k in ("client_port", "server_name"):
                        if k in data:
                            cfg[k] = data[k]
                            changed.append(k)
                    cfg_ref[0] = cfg
                    save_cfg(cfg)
                    log(f"Config updated: {changed}")
                    _emit("config_changed", cfg)
                    self.send_json(200, {"status":"ok", "config": cfg})
                except Exception as e:
                    self.send_json(400, {"error": str(e)})

            # ── Ping a client back ─────────────────────────────────────────
            elif p == "/ping-client":
                try:
                    data = self.body()
                    name = data.get("name","")
                    with _lock:
                        clients = load_clients()
                    info = clients.get(name)
                    if not info:
                        return self.send_json(404, {"error": "client not found"})
                    ip = info["ip"]
                    # ICMP ping
                    flag = "-n" if sys.platform == "win32" else "-c"
                    result = subprocess.run(
                        ["ping", flag, "3", "-W", "2", ip],
                        capture_output=True, timeout=10
                    )
                    alive = result.returncode == 0
                    log(f"PING {name} ({ip}): {'alive' if alive else 'no response'}")
                    self.send_json(200, {"alive": alive, "ip": ip})
                except Exception as e:
                    self.send_json(500, {"error": str(e)})

            # ── Delete a client record ─────────────────────────────────────
            elif p == "/delete-client":
                try:
                    name = self.body().get("name","")
                    with _lock:
                        clients = load_clients()
                        if name in clients:
                            del clients[name]
                            save_clients(clients)
                            log(f"DEL  {name}")
                            _emit("client_deleted", {"name": name})
                    self.send_json(200, {"status":"ok"})
                except Exception as e:
                    self.send_json(400, {"error": str(e)})

            else:
                self.send_json(404, {"error":"not found"})

        def do_OPTIONS(self):
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin","*")
            self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS")
            self.send_header("Access-Control-Allow-Headers","Content-Type")
            self.end_headers()

    return Handler

# ── Start servers ─────────────────────────────────────────────────────────────
def start(cfg_override=None):
    cfg = load_cfg()
    if cfg_override:
        cfg.update(cfg_override)
    cfg_ref = [cfg]  # mutable reference so handler can see updates

    client_port = cfg["client_port"]
    gui_port    = cfg["gui_port"]

    handler = make_handler(cfg_ref)

    client_srv = HTTPServer(("0.0.0.0", client_port), handler)
    gui_srv    = HTTPServer(("127.0.0.1", gui_port),  handler)

    threading.Thread(target=client_srv.serve_forever, daemon=True).start()
    threading.Thread(target=gui_srv.serve_forever,    daemon=True).start()

    log(f"NEXUS engine online — clients:{client_port}  gui:{gui_port}  ip:{get_local_ip()}")
    return cfg_ref, client_srv, gui_srv

if __name__ == "__main__":
    cfg_ref, cs, gs = start()
    log("Running standalone (Termux mode). Ctrl+C to stop.")
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        log("Shutting down.")
