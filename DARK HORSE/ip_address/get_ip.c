#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#ifdef _WIN32
  #include <winsock2.h>
  #pragma comment(lib, "ws2_32.lib")
#else
  #include <sys/socket.h>
  #include <arpa/inet.h>
  #include <unistd.h>
  #include <netdb.h>
#endif

void get_local_ip(char *ip_buf, size_t buf_len) {
    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock < 0) { strncpy(ip_buf, "unavailable", buf_len); return; }

    struct sockaddr_in target;
    memset(&target, 0, sizeof(target));
    target.sin_family      = AF_INET;
    target.sin_addr.s_addr = inet_addr("8.8.8.8");
    target.sin_port        = htons(80);

    connect(sock, (struct sockaddr *)&target, sizeof(target));

    struct sockaddr_in addr;
    socklen_t len = sizeof(addr);
    getsockname(sock, (struct sockaddr *)&addr, &len);
    close(sock);

    strncpy(ip_buf, inet_ntoa(addr.sin_addr), buf_len - 1);
    ip_buf[buf_len - 1] = '\0';
}

void get_hostname(char *buf, size_t buf_len) {
    gethostname(buf, buf_len);
}

int main(void) {
    char hostname[256], local_ip[64];
    get_hostname(hostname, sizeof(hostname));
    get_local_ip(local_ip, sizeof(local_ip));

    printf("Hostname:  %s\n", hostname);
    printf("Local IP:  %s\n", local_ip);
    // For public IP use libcurl:
    // curl_easy_setopt(curl, CURLOPT_URL, "https://api.ipify.org?format=json");
    return 0;
}
// Compile: gcc -o get_ip get_ip.c
