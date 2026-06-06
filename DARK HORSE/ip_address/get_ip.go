package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
)

func getLocalIP() string {
	conn, err := net.Dial("udp", "8.8.8.8:80")
	if err != nil {
		return "unavailable"
	}
	defer conn.Close()
	return conn.LocalAddr().(*net.UDPAddr).IP.String()
}

func getPublicIP() (string, error) {
	resp, err := http.Get("https://api.ipify.org?format=json")
	if err != nil {
		return "", err
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)
	var result map[string]string
	json.Unmarshal(body, &result)
	return result["ip"], nil
}

func main() {
	fmt.Println("Local IP: ", getLocalIP())
	publicIP, err := getPublicIP()
	if err != nil {
		fmt.Println("Public IP: error -", err)
	} else {
		fmt.Println("Public IP:", publicIP)
	}
}
// Run: go run get_ip.go
