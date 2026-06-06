# IP Address Acquisition — Multi-Language Examples

Each file retrieves the **local IP** (via UDP socket trick) and, where applicable, the **public IP** (via `https://api.ipify.org`).

| File        | Language   | Run / Compile                          |
|-------------|------------|----------------------------------------|
| get_ip.py   | Python 3   | `python3 get_ip.py`                    |
| get_ip.cpp  | C++        | `g++ -o get_ip get_ip.cpp && ./get_ip` |
| get_ip.js   | JavaScript | `node get_ip.js`                       |
| get_ip.go   | Go         | `go run get_ip.go`                     |
| get_ip.c    | C          | `gcc -o get_ip get_ip.c && ./get_ip`   |

## Technique
All implementations use the **UDP connect trick**: open a UDP socket and "connect" to an external address (8.8.8.8:80). No data is sent — the OS picks the outbound interface, letting us read the local IP from the socket's bound address.

## Public IP
Python, JavaScript, and Go fetch the public IP from the ipify API.  
C and C++ examples include comments on how to extend with **libcurl**.
