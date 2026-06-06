#!/usr/bin/env python3
"""
NEXUS Terminal Dashboard — Termux Edition
Rich ASCII dashboard with live updates, IP banner, client management.
"""

import os, sys, time, json, threading, subprocess, datetime, socket
sys.path.insert(0, os.path.dirname(__file__))

# Try rich for beautiful terminal UI, fall back to plain
try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.live import Live
    from rich.text import Text
    from rich.columns import Columns
    from rich import box
    from rich.prompt import Prompt, Confirm
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

import server_core as core

console = Console() if HAS_RICH else None

NEXUS_BANNER = r"""
 ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗
 ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝
 ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗
 ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║
 ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║
 ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝
      IP TRACKING SERVER  •  TERMUX EDITION
"""

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]; s.close(); return ip
    except: return "127.0.0.1"

def status_color(s):
    return {"online": "green", "idle": "yellow", "offline": "red"}.get(s, "white")

def status_icon(s):
    return {"online": "●", "idle": "◐", "offline": "○"}.get(s, "?")

def age_str(ts):
    if not ts: return "never"
    diff = time.time() - ts
    if diff < 60:   return f"{int(diff)}s ago"
    if diff < 3600: return f"{int(diff/60)}m ago"
    return f"{int(diff/3600)}h ago"

# ── Rich dashboard ─────────────────────────────────────────────────────────────
def build_dashboard(cfg_ref):
    cfg     = cfg_ref[0]
    clients = core.load_clients()
    my_ip   = get_ip()

    layout = Layout()
    layout.split_column(
        Layout(name="header", size=12),
        Layout(name="stats",  size=3),
        Layout(name="table"),
        Layout(name="footer", size=3),
    )

    # ── Header / Banner ───────────────────────────────────────────────────────
    banner_text = Text(NEXUS_BANNER, style="bold cyan", justify="center")
    ip_line     = Text(f"  SERVER IP: {my_ip}  •  PORT: {cfg['client_port']}  •  {datetime.datetime.now().strftime('%H:%M:%S')}",
                       style="bold green", justify="center")
    header_group = Text.assemble(banner_text, "\n", ip_line)
    layout["header"].update(Panel(header_group, border_style="cyan", padding=(0,1)))

    # ── Stats bar ─────────────────────────────────────────────────────────────
    total   = len(clients)
    online  = sum(1 for c in clients.values() if core.client_status(c) == "online")
    idle    = sum(1 for c in clients.values() if core.client_status(c) == "idle")
    offline = total - online - idle

    stats = Text()
    stats.append(f"  CLIENTS: {total}  ", style="bold white")
    stats.append(f"● {online} ONLINE  ", style="bold green")
    stats.append(f"◐ {idle} IDLE  ",     style="bold yellow")
    stats.append(f"○ {offline} OFFLINE", style="bold red")
    layout["stats"].update(Panel(stats, border_style="dim white"))

    # ── Client table ──────────────────────────────────────────────────────────
    table = Table(
        box=box.SIMPLE_HEAD,
        border_style="cyan",
        header_style="bold cyan",
        show_lines=True,
        expand=True,
    )
    table.add_column("STATUS", width=8, justify="center")
    table.add_column("NAME",   style="bold white", min_width=16)
    table.add_column("CURRENT IP", style="bold green", min_width=16)
    table.add_column("LAST SEEN",  min_width=12)
    table.add_column("LAST CHANGE", min_width=18)
    table.add_column("CHANGES", justify="right", min_width=8)

    for name, info in sorted(clients.items()):
        st    = core.client_status(info)
        col   = status_color(st)
        icon  = status_icon(st)
        hist  = info.get("history", [])
        table.add_row(
            Text(f" {icon} {st.upper()}", style=f"bold {col}"),
            name,
            info.get("ip", "—"),
            age_str(info.get("last_seen", 0)),
            info.get("last_changed", "—"),
            str(len(hist)),
        )

    if not clients:
        table.add_row("—", "[dim]No clients yet[/dim]", "—", "—", "—", "—")

    layout["table"].update(Panel(table, title="[bold cyan]CONNECTED CLIENTS[/]", border_style="cyan"))

    # ── Footer ────────────────────────────────────────────────────────────────
    footer = Text("  [R] Refresh  [H] History  [P] Ping  [U] Update Server IP  [D] Delete  [Q] Quit",
                  style="dim white")
    layout["footer"].update(Panel(footer, border_style="dim"))

    return layout

# ── Plain fallback (no rich) ──────────────────────────────────────────────────
def plain_dashboard(cfg_ref):
    os.system("clear")
    print(NEXUS_BANNER)
    cfg     = cfg_ref[0]
    clients = core.load_clients()
    my_ip   = get_ip()
    print(f"  Server IP : {my_ip}  Port: {cfg['client_port']}")
    print(f"  Time      : {datetime.datetime.now().strftime('%H:%M:%S')}")
    print("─" * 70)
    if not clients:
        print("  No clients yet.")
    for name, info in sorted(clients.items()):
        st   = core.client_status(info)
        icon = status_icon(st)
        print(f"  {icon} {name:<20} {info.get('ip','—'):<18} {st.upper():<8}  last:{age_str(info.get('last_seen',0))}")
    print("─" * 70)
    print("  [R]efresh  [H]istory  [P]ing  [U]pdate IP  [D]elete  [Q]uit")

# ── Interactive menu actions ──────────────────────────────────────────────────
def show_history(clients):
    if HAS_RICH:
        console.print("\n[bold cyan]CLIENT HISTORY[/bold cyan]")
        names = list(clients.keys())
        for i, n in enumerate(names):
            console.print(f"  [{i+1}] {n}")
        choice = Prompt.ask("Select client #", default="1")
        try:
            name = names[int(choice)-1]
        except: return
        hist = clients[name].get("history", [])
        t = Table(box=box.SIMPLE, title=f"History — {name}", header_style="cyan")
        t.add_column("TIME"); t.add_column("IP", style="green")
        for h in reversed(hist[-30:]):
            t.add_row(h.get("time","—"), h.get("ip","—"))
        console.print(t)
        input("\nPress Enter to return...")
    else:
        print("\nHistory — enter client name:")
        name = input("> ").strip()
        hist = clients.get(name, {}).get("history", [])
        for h in reversed(hist[-20:]):
            print(f"  {h.get('time','—')}  →  {h.get('ip','—')}")
        input("Enter to return...")

def ping_client(cfg_ref):
    clients = core.load_clients()
    if HAS_RICH:
        console.print("\n[bold cyan]PING CLIENT[/bold cyan]")
        names = list(clients.keys())
        for i, n in enumerate(names):
            console.print(f"  [{i+1}] {n}  ({clients[n].get('ip','?')})")
        choice = Prompt.ask("Select #", default="1")
        try: name = names[int(choice)-1]
        except: return
    else:
        print("\nPing — enter client name:"); name = input("> ").strip()

    info = clients.get(name)
    if not info:
        print("Client not found."); time.sleep(1); return
    ip   = info["ip"]
    flag = "-n" if sys.platform == "win32" else "-c"
    print(f"  Pinging {name} @ {ip} ...")
    result = subprocess.run(["ping", flag, "4", ip], capture_output=False)
    alive  = result.returncode == 0
    msg    = f"{'ALIVE' if alive else 'NO RESPONSE'}"
    if HAS_RICH:
        col = "green" if alive else "red"
        console.print(f"  [{col}]{msg}[/{col}]")
    else:
        print(f"  Result: {msg}")
    input("Enter to return...")

def update_server_ip(cfg_ref):
    """
    Push a new 'redirect IP' to all clients — clients poll /config and
    will automatically switch to reporting to the new IP.
    """
    my_ip = get_ip()
    if HAS_RICH:
        console.print(f"\n[bold cyan]UPDATE SERVER IP[/bold cyan]")
        console.print(f"  Current detected IP: [green]{my_ip}[/green]")
        console.print("  Clients poll /config every 60s and auto-switch.")
        new_port = Prompt.ask("  New client port", default=str(cfg_ref[0]["client_port"]))
        new_name = Prompt.ask("  Server name",     default=cfg_ref[0].get("server_name","NEXUS"))
    else:
        print(f"\nCurrent IP: {my_ip}")
        new_port = input(f"  New port [{cfg_ref[0]['client_port']}]: ").strip() or str(cfg_ref[0]["client_port"])
        new_name = input(f"  Server name [{cfg_ref[0].get('server_name','NEXUS')}]: ").strip() or cfg_ref[0].get("server_name","NEXUS")

    cfg_ref[0]["client_port"] = int(new_port)
    cfg_ref[0]["server_name"] = new_name
    core.save_cfg(cfg_ref[0])
    core.log(f"Config updated via dashboard — port:{new_port} name:{new_name}")
    print("  [OK] Config saved. Clients will auto-update on next poll.")
    time.sleep(1.5)

def delete_client(cfg_ref):
    clients = core.load_clients()
    if HAS_RICH:
        console.print("\n[bold red]DELETE CLIENT[/bold red]")
        names = list(clients.keys())
        for i, n in enumerate(names):
            console.print(f"  [{i+1}] {n}")
        choice = Prompt.ask("Select #", default="1")
        try: name = names[int(choice)-1]
        except: return
        if not Confirm.ask(f"  Delete [red]{name}[/red]?", default=False):
            return
    else:
        print("\nDelete — enter client name:"); name = input("> ").strip()

    with core._lock:
        c = core.load_clients()
        if name in c:
            del c[name]
            core.save_clients(c)
            core.log(f"Deleted client: {name}")
    print(f"  Deleted {name}.")
    time.sleep(1)

# ── Main loop ─────────────────────────────────────────────────────────────────
def main():
    # Install rich if missing
    if not HAS_RICH:
        print("Installing rich for better UI...")
        subprocess.run([sys.executable, "-m", "pip", "install", "rich", "--break-system-packages", "-q"])
        print("Please restart the dashboard: python3 nexus_termux.py")
        sys.exit(0)

    # Start server engine
    cfg_ref, _, _ = core.start()

    os.system("clear")
    if HAS_RICH:
        console.print(Text(NEXUS_BANNER, style="bold cyan"))
        console.print(f"[green]  NEXUS engine started on {get_ip()}:{cfg_ref[0]['client_port']}[/green]")
        time.sleep(1.5)

    # Live dashboard loop
    while True:
        if HAS_RICH:
            console.clear()
            console.print(build_dashboard(cfg_ref))
        else:
            plain_dashboard(cfg_ref)

        # Non-blocking key read
        import select
        print("  > ", end="", flush=True)
        ready, _, _ = select.select([sys.stdin], [], [], 5)
        if ready:
            key = sys.stdin.readline().strip().lower()
        else:
            key = ""

        clients = core.load_clients()
        if   key == "q": break
        elif key == "h": show_history(clients)
        elif key == "p": ping_client(cfg_ref)
        elif key == "u": update_server_ip(cfg_ref)
        elif key == "d": delete_client(cfg_ref)
        elif key == "r": pass  # just refresh
        # else: auto-refresh on timeout

    if HAS_RICH:
        console.print("[yellow]NEXUS shutting down.[/yellow]")
    else:
        print("NEXUS shutting down.")

if __name__ == "__main__":
    main()
