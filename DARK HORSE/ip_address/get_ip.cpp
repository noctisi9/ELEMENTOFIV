#include <iostream>
#include <string>
#include <cstring>
#ifdef _WIN32
  #include <winsock2.h>
  #pragma comment(lib, "ws2_32.lib")
#else
  #include <sys/socket.h>
  #include <arpa/inet.h>
  #include <unistd.h>
  #include <netdb.h>
#endif

std::string getLocalIP() {
    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock < 0) return "unavailable";

    sockaddr_in loopback{};
    loopback.sin_family = AF_INET;
    loopback.sin_addr.s_addr = inet_addr("8.8.8.8");
    loopback.sin_port = htons(80);

    connect(sock, (sockaddr*)&loopback, sizeof(loopback));

    sockaddr_in addr{};
    socklen_t len = sizeof(addr);
    getsockname(sock, (sockaddr*)&addr, &len);
    close(sock);

    return inet_ntoa(addr.sin_addr);
}

std::string getHostname() {
    char hostname[256];
    gethostname(hostname, sizeof(hostname));
    return std::string(hostname);
}

int main() {
    std::cout << "Hostname:  " << getHostname() << std::endl;
    std::cout << "Local IP:  " << getLocalIP() << std::endl;
    return 0;
}
// Compile: g++ -o get_ip get_ip.cpp
// For public IP, use libcurl: curl_easy_setopt(curl, CURLOPT_URL, "https://api.ipify.org");
