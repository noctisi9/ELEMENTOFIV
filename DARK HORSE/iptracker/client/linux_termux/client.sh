#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# IPTracker Client — Linux & Termux (Android)
# Reports this machine's IP to the server on:
#   • Startup / boot
#   • Every INTERVAL seconds (heartbeat)
#   • Whenever the IP changes
#
# Usage:
#   ./client.sh              — run the client loop
#   ./client.sh --install    — install auto-start (systemd / Termux boot)
#   ./client.sh --uninstall  — remove auto-start
# ─────────────────────────────────────────────────────────────────────────────

# ── Config (EDIT THESE) ───────────────────────────────────────────────────────
SERVER_IP="CHANGE_ME"        # e.g. 192.168.1.10
SERVER_PORT=5555
CLIENT_NAME="$(hostname)"    # or hardcode: CLIENT_NAME="my-phone"
INTERVAL=60                  # heartbeat every 60 seconds
# ─────────────────────────────────────────────────────────────────────────────

SERVER_URL="http://${SERVER_IP}:${SERVER_PORT}/report"
SCRIPT_PATH="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
LOG_FILE="$(dirname "$SCRIPT_PATH")/client.log"

# ── Detect environment ────────────────────────────────────────────────────────
is_termux() {
  [ -n "$TERMUX_VERSION" ] || [ -d "/data/data/com.termux" ]
}

# ── Logging ───────────────────────────────────────────────────────────────────
log() {
  local ts msg
  ts=$(date "+%Y-%m-%d %H:%M:%S")
  msg="[$ts] $1"
  echo "$msg"
  echo "$msg" >> "$LOG_FILE" 2>/dev/null
}

# ── Get outbound local IP ─────────────────────────────────────────────────────
get_ip() {
  # Try via UDP trick (works offline too, just picks the right interface)
  python3 -c "
import socket
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(('8.8.8.8', 80))
    print(s.getsockname()[0])
    s.close()
except:
    print('127.0.0.1')
" 2>/dev/null
}

# ── Send IP to server ─────────────────────────────────────────────────────────
send_ip() {
  local ip="$1"
  local payload
  payload="{\"name\":\"${CLIENT_NAME}\",\"ip\":\"${ip}\"}"
  curl -sf \
    -X POST \
    -H "Content-Type: application/json" \
    -d "$payload" \
    --connect-timeout 10 \
    --max-time 15 \
    "$SERVER_URL" > /dev/null 2>&1
  return $?
}

# ── Main loop ─────────────────────────────────────────────────────────────────
main_loop() {
  if [ "$SERVER_IP" = "CHANGE_ME" ]; then
    echo "ERROR: Set SERVER_IP in this script before running."
    exit 1
  fi

  log "IPTracker client starting. Name=${CLIENT_NAME}, Server=${SERVER_IP}:${SERVER_PORT}"

  local last_ip=""
  local last_sent=0

  while true; do
    local ip
    ip=$(get_ip)
    local now
    now=$(date +%s)
    local elapsed=$(( now - last_sent ))

    if [ "$ip" != "$last_ip" ] || [ "$elapsed" -ge "$INTERVAL" ]; then
      if [ -n "$last_ip" ] && [ "$ip" != "$last_ip" ]; then
        log "IP changed: ${last_ip} → ${ip}"
      fi

      if send_ip "$ip"; then
        last_ip="$ip"
        last_sent="$now"
        log "Reported IP: ${ip}"
      else
        log "Send failed, retrying in 15s..."
        sleep 15
        continue
      fi
    fi

    sleep 10
  done
}

# ── Install auto-start ────────────────────────────────────────────────────────
install() {
  if is_termux; then
    # Termux:Boot — runs on Android boot
    if ! command -v termux-boot &>/dev/null; then
      echo "Install Termux:Boot app from F-Droid, then re-run --install"
      echo "Alternatively, add this to ~/.bashrc: bash \"$SCRIPT_PATH\" &"
      exit 1
    fi
    local boot_dir="$HOME/.termux/boot"
    mkdir -p "$boot_dir"
    cat > "$boot_dir/iptracker.sh" << EOF
#!/usr/bin/env bash
# Auto-started by Termux:Boot
sleep 5  # let network come up
bash "$SCRIPT_PATH" >> "$LOG_FILE" 2>&1 &
EOF
    chmod +x "$boot_dir/iptracker.sh"
    echo "[OK] Termux boot script installed at $boot_dir/iptracker.sh"
    echo "     Make sure Termux:Boot app is installed and has battery optimization disabled."

  else
    # Linux — use systemd
    local service_name="iptracker-client"
    local service_file="/etc/systemd/system/${service_name}.service"
    local user_service_dir="$HOME/.config/systemd/user"

    # Try user-level systemd first (no root needed)
    mkdir -p "$user_service_dir"
    cat > "$user_service_dir/${service_name}.service" << EOF
[Unit]
Description=IPTracker Client
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/bin/env bash "$SCRIPT_PATH"
Restart=always
RestartSec=15
StandardOutput=append:$LOG_FILE
StandardError=append:$LOG_FILE

[Install]
WantedBy=default.target
EOF
    systemctl --user daemon-reload
    systemctl --user enable "$service_name"
    systemctl --user start "$service_name"
    echo "[OK] Systemd user service installed and started."
    echo "     Check status: systemctl --user status $service_name"
    echo "     View logs:    journalctl --user -u $service_name -f"
  fi
}

uninstall() {
  if is_termux; then
    rm -f "$HOME/.termux/boot/iptracker.sh"
    echo "[OK] Termux boot script removed."
  else
    local service_name="iptracker-client"
    systemctl --user stop "$service_name" 2>/dev/null
    systemctl --user disable "$service_name" 2>/dev/null
    rm -f "$HOME/.config/systemd/user/${service_name}.service"
    systemctl --user daemon-reload
    echo "[OK] Systemd service removed."
  fi
}

# ── Entry point ───────────────────────────────────────────────────────────────
case "$1" in
  --install)   install ;;
  --uninstall) uninstall ;;
  *)           main_loop ;;
esac
