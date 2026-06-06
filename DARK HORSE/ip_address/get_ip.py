import socket
import urllib.request
import json

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()

def get_public_ip():
    with urllib.request.urlopen("https://api.ipify.org?format=json") as res:
        return json.loads(res.read())["ip"]

if __name__ == "__main__":
    print(f"Local IP:  {get_local_ip()}")
    print(f"Public IP: {get_public_ip()}")
