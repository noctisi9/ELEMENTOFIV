#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# IPTracker Client — Linux (Silent Edition)
# Completely headless. No output after install. No tray. No notifications.
# Survives reboots via systemd user service.
#
# Usage:
#   ./client_linux.sh --install --server-ip 192.168.1.10
#   ./client_linux.sh --uninstall
#   ./client_linux.sh            ← run loop directly (called by systemd)
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

# ── Paths ─────────────────────────────────────────────────────────────────────
SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/iptracker"
CONFIG_FILE="$CONFIG_DIR/config"
LOG_FILE="$CONFIG_DIR/client.log"
SERVICE_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
SERVICE_NAME="iptracker-client"
SERVICE_FILE="$SERVICE_DIR/${SERVICE_NAME}.service"

# ── Defaults (overridden by config file) ─────────────────────────────────────
SERVER_IP=""
SERVER_PORT="5555"
CLIENT_NAME="$(hostname 2>/dev/null || echo 'linux-device')"
INTERVAL=60

# ── Logging (silent to terminal, writes to file only) ────────────────────────
log() {
    mkdir -p "$CONFIG_DIR"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
}

# ── Load config ───────────────────────────────────────────────────────────────
load_config() {
    if [[ -f "$CONFIG_FILE" ]]; then
        # shellcheck disable=SC1090
        source "$CONFIG_FILE"
    fi
}

# ── Save config ───────────────────────────────────────────────────────────────
save_config() {
    mkdir -p "$CONFIG_DIR"
    cat > "$CONFIG_FILE" << EOF
SERVER_IP="$SERVER_IP"
SERVER_PORT="$SERVER_PORT"
CLIENT_NAME="$CLIENT_NAME"
INTERVAL=$INTERVAL
EOF
    chmod 600 "$CONFIG_FILE"
}

# ── Get outbound local IP ─────────────────────────────────────────────────────
get_ip() {
    python3 -c "
import socket
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(('8.8.8.8', 80))
    print(s.getsockname()[0])
    s.close()
except:
    import subprocess, re
    out = subprocess.getoutput('ip route get 8.8.8.8 2>/dev/null')
    m = re.search(r'src (\d+\.\d+\.\d+\.\d+)', out)
    print(m.group(1) if m else '127.0.0.1')
" 2>/dev/null || echo "127.0.0.1"
}

# ── Send IP to server ─────────────────────────────────────────────────────────
send_ip() {
    local ip="$1"
    curl -sf \
        -X POST \
        -H "Content-Type: application/json" \
        -d "{\"name\":\"${CLIENT_NAME}\",\"ip\":\"${ip}\"}" \
        --connect-timeout 10 \
        --max-time 15 \
        "http://${SERVER_IP}:${SERVER_PORT}/report" \
        > /dev/null 2>&1
}

# ── Install ───────────────────────────────────────────────────────────────────
install() {
    local server_ip=""
    local server_port="5555"
    local client_name
    client_name="$(hostname 2>/dev/null || echo 'linux-device')"
    local interval=60

    # Parse install args
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --server-ip)   server_ip="$2";    shift 2 ;;
            --server-port) server_port="$2";  shift 2 ;;
            --name)        client_name="$2";  shift 2 ;;
            --interval)    interval="$2";     shift 2 ;;
            *) shift ;;
        esac
    done

    if [[ -z "$server_ip" ]]; then
        echo "ERROR: --server-ip is required."
        echo "Usage: $0 --install --server-ip 192.168.1.10"
        exit 1
    fi

    # Test connection
    echo -n "Testing connection to $server_ip:$server_port ... "
    if curl -sf --connect-timeout 8 "http://${server_ip}:${server_port}/ping" > /dev/null 2>&1; then
        echo "OK"
    else
        echo "FAILED"
        echo "Cannot reach server. Check IP and ensure server.py is running."
        exit 1
    fi

    # Save config
    SERVER_IP="$server_ip"
    SERVER_PORT="$server_port"
    CLIENT_NAME="$client_name"
    INTERVAL="$interval"
    save_config

    # Install systemd user service
    mkdir -p "$SERVICE_DIR"
    cat > "$SERVICE_FILE" << EOF
[Unit]
Description=IPTracker Client
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/bin/env bash "$SELF"
Restart=always
RestartSec=15
StandardOutput=append:$LOG_FILE
StandardError=append:$LOG_FILE
# No terminal, fully silent
Environment=TERM=dumb

[Install]
WantedBy=default.target
EOF

    # Enable and start
    systemctl --user daemon-reload
    systemctl --user enable "$SERVICE_NAME" --quiet
    systemctl --user start  "$SERVICE_NAME"

    # Enable lingering so service runs even when user is logged out
    loginctl enable-linger "$USER" 2>/dev/null || true

    echo "[OK] IPTracker installed and running silently."
    echo "     Config: $CONFIG_FILE"
    echo "     Log:    $LOG_FILE"
    echo "     Status: systemctl --user status $SERVICE_NAME"
}

# ── Uninstall ─────────────────────────────────────────────────────────────────
uninstall() {
    systemctl --user stop    "$SERVICE_NAME" 2>/dev/null || true
    systemctl --user disable "$SERVICE_NAME" --quiet 2>/dev/null || true
    rm -f "$SERVICE_FILE"
    systemctl --user daemon-reload
    echo "[OK] IPTracker removed."
}

# ── Main loop ─────────────────────────────────────────────────────────────────
main_loop() {
    load_config

    if [[ -z "$SERVER_IP" ]]; then
        echo "No config found. Run: $0 --install --server-ip <ip>"
        exit 1
    fi

    log "IPTracker starting. Name=$CLIENT_NAME Server=${SERVER_IP}:${SERVER_PORT}"

    local last_ip=""
    local last_sent=0

    while true; do
        local ip now elapsed
        ip="$(get_ip)"
        now="$(date +%s)"
        elapsed=$(( now - last_sent ))

        if [[ "$ip" != "$last_ip" ]] || [[ "$elapsed" -ge "$INTERVAL" ]]; then
            if [[ -n "$last_ip" && "$ip" != "$last_ip" ]]; then
                log "IP changed: ${last_ip} → ${ip}"
            fi
            if send_ip "$ip"; then
                last_ip="$ip"
                last_sent="$now"
                log "Reported: $ip"
            else
                log "Send failed, retry in 15s"
                sleep 15
                continue
            fi
        fi

        sleep 10
    done
}

# ── Entry ─────────────────────────────────────────────────────────────────────
case "${1:-}" in
    --install)   shift; install "$@" ;;
    --uninstall) uninstall ;;
    *)           main_loop ;;
esac
