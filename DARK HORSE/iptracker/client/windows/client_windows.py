#!/usr/bin/env python3
"""
IPTracker Client — Windows
Sends this machine's IP to the server on:
  - Startup
  - Every N minutes (heartbeat)
  - Whenever the IP changes

Auto-installs itself into Windows Task Scheduler on first run with --install flag.
"""

import sys
import os
import time
import json
import socket
import urllib.request
import urllib.error
import subprocess
import datetime

# ── Config (edit these) ───────────────────────────────────────────────────────
SERVER_IP   = "CHANGE_ME"       # e.g. "192.168.1.10" — IP of the machine running server.py
SERVER_PORT = 5555
CLIENT_NAME = socket.gethostname()   # or set a custom name e.g. "my-laptop"
INTERVAL    = 60                     # heartbeat every 60 seconds
# ─────────────────────────────────────────────────────────────────────────────

SERVER_URL  = f"http://{SERVER_IP}:{SERVER_PORT}/report"
LOG_FILE    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "client.log")

def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass

def get_local_ip():
    """Get outbound-facing local IP."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def send_ip(ip):
    """POST IP to server. Returns True on success."""
    payload = json.dumps({"name": CLIENT_NAME, "ip": ip}).encode()
    req = urllib.request.Request(
        SERVER_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
            return True
    except urllib.error.URLError as e:
        log(f"Send failed: {e.reason}")
        return False
    except Exception as e:
        log(f"Send error: {e}")
        return False

def install_task():
    """Register this script in Windows Task Scheduler to run at logon."""
    script = os.path.abspath(__file__)
    python = sys.executable
    task_name = "IPTrackerClient"
    cmd = [
        "schtasks", "/Create", "/F",
        "/TN", task_name,
        "/TR", f'"{python}" "{script}"',
        "/SC", "ONLOGON",
        "/RL", "HIGHEST",
        "/DELAY", "0000:30"   # 30-second delay after logon
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"[OK] Task '{task_name}' created — will run at every logon.")
    else:
        print(f"[ERROR] Could not create task:\n{result.stderr}")
        print("Try running this script as Administrator.")

def uninstall_task():
    task_name = "IPTrackerClient"
    subprocess.run(["schtasks", "/Delete", "/F", "/TN", task_name])
    print(f"[OK] Task '{task_name}' removed.")

def main_loop():
    if SERVER_IP == "CHANGE_ME":
        print("ERROR: Set SERVER_IP in this script before running.")
        sys.exit(1)

    log(f"IPTracker client starting. Name={CLIENT_NAME}, Server={SERVER_IP}:{SERVER_PORT}")
    last_ip = None
    last_sent = 0

    while True:
        ip = get_local_ip()
        now = time.time()
        changed = ip != last_ip
        due = (now - last_sent) >= INTERVAL

        if changed or due:
            if changed and last_ip is not None:
                log(f"IP changed: {last_ip} → {ip}")
            ok = send_ip(ip)
            if ok:
                last_ip = ip
                last_sent = now
            else:
                # retry faster if send failed
                time.sleep(15)
                continue

        time.sleep(10)  # check every 10 seconds for IP changes

if __name__ == "__main__":
    if "--install" in sys.argv:
        install_task()
    elif "--uninstall" in sys.argv:
        uninstall_task()
    else:
        main_loop()
