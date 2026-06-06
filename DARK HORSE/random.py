#!/usr/bin/env python3
import os
import sys
import json
import time
import getpass
import base64
import shutil
import subprocess
from pathlib import Path

# -----------------------------
# 1. PATHS & GLOBALS
# -----------------------------
ROOT = Path.cwd() / "noctis"
DATA_DIR = ROOT / "data"
BANNERS_DIR = ROOT / "banners"
TOOLS_DIR = ROOT / "tools"
PERSONAL_DIR = TOOLS_DIR / "personal"
USERS_FILE = ROOT / "users.json"

EYE_PATH = BANNERS_DIR / "noctis_eye_ascii.txt"
CROWN_PATH = BANNERS_DIR / "crown.txt"

# Exact System Dependencies from your setup
SYSTEM_DEPENDENCIES = {
    "python": {"display": "Python 3 Runtime", "install": ["pkg install -y python"]},
    "nodejs": {"display": "Node.js Runtime", "install": ["pkg install -y nodejs"]},
    "git": {"display": "Git Version Control", "install": ["pkg install -y git"]},
    "clang": {"display": "C/C++ Compiler (Clang)", "install": ["pkg install -y clang"]},
    "flask": {"display": "Flask Web Framework", "install": ["pip install flask"]},
    "requests": {"display": "Python Requests Library", "install": ["pip install requests"]},
}

# -----------------------------
# 2. VISUAL ENGINE (CENTERING & ANIMATION)
# -----------------------------
def clear():
    os.system("clear" if os.name != "nt" else "cls")

def get_center_padding(text_width):
    term_width = shutil.get_terminal_size().columns
    return max(0, (term_width - text_width) // 2)

def animate_ascii(file_path):
    """Centers the ASCII based on the longest line and animates line-by-line."""
    if not file_path.exists():
        return
    
    lines = file_path.read_text().splitlines()
    if not lines:
        return

    # Find the visual width of the ASCII block to center it as a group
    max_line_width = max(len(line) for line in lines)
    padding = get_center_padding(max_line_width)

    for line in lines:
        # Print with calculated padding to ensure it's centered on screen
        print(" " * padding + line)
        time.sleep(0.01) # Ultra-smooth scan
    print("\n")

def boot_sequence():
    clear()
    term_width = shutil.get_terminal_size().columns
    logs = [
        "> INITIALIZING NOCTIS CORE...",
        "> SYNCING ARCHIVE_OF_FORGOTTEN_KING...",
        "> CALIBRATING VISUAL SENSORS...",
        "> ACCESS GRANTED."
    ]
    for log in logs:
        print(log.center(term_width))
        time.sleep(0.4)
    time.sleep(0.5)

# -----------------------------
# 3. ASSET GENERATION (EXACT TEXT)
# -----------------------------
def ensure_assets():
    for d in [ROOT, DATA_DIR, BANNERS_DIR, TOOLS_DIR, PERSONAL_DIR]:
        d.mkdir(parents=True, exist_ok=True)
    
    # Writing the exact ASCII from your file
    if not EYE_PATH.exists():
        EYE_PATH.write_text("""                                                                                                                         
                                                                                                                        
                                                                                                                        
                                                                                                                        
                                                                                                                        
                                                                                                                        
                                                                                                                        
                                                                                                                        
                                                                                                                        
                                                                                                                        
                                                         .   .                                                          
                                                         -.  :.                                                         
                                                        .:.  :.                                                         
                                                        :-.  ::.                                                        
                                                       :::   :::                                                        
                                                       ..:. .:::                                                        
                                                         .::-.                                                          
                                                  ...     .:.      ..                                                   
                                                 .      ..:::.       ..                                                 
                                              ...   ..::::...:::::..   ..                                               
                                             .. ..:::...      .....::..   .                                             
                                           .  .:::..               ..:::.. ...                                          
                                         . ..:..                       ..::.                                            
                                         ..:..      .:.::...::..:...     .::..                                          
                                       .:::   ...:::::::::::::::::::::::.   .::.                                        
                                     ..:..  ..:::::::::::::::::::::::::::..   .:..                                      
                                    :::   .::::::::::::::::::::::::::::::::::.  .-..                                    
                                  .:..  .:::::::::::::::::.....:::::::::::::::.  ..::.                                  
                                .::.   .:::::::::::::..         ..:::::::::::::.   .::.                                 
                             ..::.    :::::::::::.                  .::::::::::::.    ::.                               
                            .:..    ..::::::::::.         ....        .:::::::::::.    ..:.                             
                         .:::       :::::::::::       ..::::::::.       :::::::::::       :::                           
                       .::.        :::::::::::     ..:::::::::::::..     .:::::::::.        ...                         
    ..               .:::         .:::::::::..     :::::::::::::::::      ::::::::::.         .::.                .     
   .:.            .:::            .:::::::::.     :::::::::::::::::::.     ::::::::::            .:::..           ::    
   ::.      ........              .:::::::::.     :::::::::::::::::::.     :::::::::.              ........      .::.   
   :::::::.::...                  .:::::::::.     :::::::::::::::::::.     ::::::::::                  ..::::.::::::.   
   .::.....::..                   .:::::::::.     :::::::::::::::::::.     :::::::::.                   .:::......:.    
   :.        ....:.               .:::::::::.     .:::::::::::::::::.     .:::::::::.               ..::..        .:.   
  ..              .:::.            :::::::::::     .:::::::::::::::.      ::::::::::            .:::.              ::   
  .:                ...::.         .::::::::::.      ..:::::::::..      ..:::::::::.         ..:...                :.   
   :.                   .:::.       :::::::::::.        ....:..        .:::::::::::       ..::..                  ...   
                           .::..     .::::::::::::                   .::::::::::::      .:...                           
                         .   ..::.    .::::::::::::..              .:::::::::::::.    :::.   .                          
                          ..    .::.   .:::::::::::::::::....::::::::::::::::::.   .::.     :                           
                           ..     .::..  .:::::::::::::::::::::::::::::::::::..  .::.     ...                           
                            .:.     .:::. .::::::::::::::::::::::::::::::::....:::.      ::.                            
                              .:.      .::.. .::::::::::::::::::::::::::.....::.       .:.                              
                               .::.      .:::....:::::::::::::::::::::....::..       .:..                               
                                 .:::.       .::::..........::::.....:::::.      .:::.                                  
                                    .......     .::::::...   ....:::::.     .......                                     
                                       ...:...:::.  ..::::   ::::..  .::.......                                         
                                              .:::.    ....:::.     .:::..                                              
                                               .:::.    .:...:.     :::.                                                
                                                .:::.   ::.  :::  .::::.                                                
                                              .:::::::  .::.::.  .::::::.                                               
                                            .:...    ..  .:::   ...    ..::                                             
                                            .             .::             ..                                            
                                                          .:.                                                           
                                                          .::                                                           
                                                         .:::.                                                          
                                                         .:::.                                                          
                                                          .:.                                                           
                                                                                                                        
                                                                                                                        
                                                                                                                         """)

    if not CROWN_PATH.exists():
        CROWN_PATH.write_text("====================  ARCHIVE OF THE FORGOTTEN KING  ====================")

# -----------------------------
# 4. SYSTEM OPTIONS
# -----------------------------
def run_setup():
    clear()
    animate_ascii(EYE_PATH)
    print("--- SYSTEM DEPENDENCY INSTALLATION ---".center(shutil.get_terminal_size().columns))
    
    for key, info in SYSTEM_DEPENDENCIES.items():
        print(f"[*] Installing {info['display']}...")
        for cmd in info['install']:
            subprocess.run(cmd, shell=True)
    
    input("\n[+] Environment Stable. Press Enter.")

def archive_menu(user):
    clear()
    animate_ascii(CROWN_PATH)
    tools = [f for f in PERSONAL_DIR.glob("*.py")]
    term_width = shutil.get_terminal_size().columns

    print(f"User: {user} | Location: Archive".center(term_width))
    print("-" * term_width)
    
    if not tools:
        print("The Archive remains silent. (No tools found)".center(term_width))
    else:
        for i, t in enumerate(tools):
            print(f"  {i+1}) {t.name}")
    
    input("\n[Enter to return]")

def uninstall_noctis():
    clear()
    term_width = shutil.get_terminal_size().columns
    print("!!! WARNING: TOTAL SYSTEM WIPE !!!".center(term_width))
    confirm = input("\nType 'DELETE' to confirm: ").strip()
    if confirm == "DELETE":
        shutil.rmtree(ROOT, ignore_errors=True)
        print("\n[+] All traces removed. System clean.")
        time.sleep(1)
        sys.exit()

# -----------------------------
# 5. MAIN EXECUTION
# -----------------------------
def main():
    ensure_assets()
    boot_sequence()
    
    # Login
    clear()
    animate_ascii(EYE_PATH)
    term_width = shutil.get_terminal_size().columns
    print("--- ENCRYPTED ACCESS ---".center(term_width))
    user = input("Username: ")
    getpass.getpass("Password: ") # Visual only for demo
    
    while True:
        clear()
        animate_ascii(EYE_PATH)
        print(f"LOGGED AS: {user}".center(term_width))
        print("-" * term_width)
        print("1) Setup: Install System Runtimes (Python, Node, C++, Flask)")
        print("2) Archive: Forgotten King Tools")
        print("3) Servers: Background Management")
        print("4) Uninstall: Remove All Noctis Files")
        print("5) Exit")
        print("-" * term_width)
        
        choice = input("Action > ")
        if choice == "1": run_setup()
        elif choice == "2": archive_menu(user)
        elif choice == "4": uninstall_noctis()
        elif choice == "5": break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit()