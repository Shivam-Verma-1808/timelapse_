//All user settings and hardware pin definitions in one place.



#pragma once
#include <IPAddress.h>
#include "secrets.h"

// ================= USER CONFIG =================
const char* WIFI_SSID   = MY_WIFI_SSID;
const char* WIFI_PASS   = MY_WIFI_PASS;
const char* CAM_ID      = "cam1";               // Change to "cam1" for second board
const char* SERVER_BASE = SERVER_BASE_URL;

IPAddress LOCAL_IP(192, 168, 0, 111);           // Change to .111 for cam1
IPAddress GATEWAY(192, 168, 0, 1);
IPAddress SUBNET(255, 255, 255, 0);

const int FALLBACK_SLEEP_SEC = 120;
const int WIFI_TIMEOUT_MS    = 10000;
const int FLASH_GPIO         = 4;
// ===============================================

// AI-Thinker ESP32-CAM Pinout
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22