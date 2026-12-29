//Handles Wi-Fi association and all HTTP/JSON communication with the RPi3.

#pragma once
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "esp_camera.h"
#include "config.h"
#include "camera_ctrl.h"

struct ServerPlan {
  bool ok            = false;
  bool shouldCapture = false;
  int  sleepSec      = FALLBACK_SLEEP_SEC;
  CameraParams cam;
};

bool connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.config(LOCAL_IP, GATEWAY, SUBNET);
  WiFi.begin(WIFI_SSID, WIFI_PASS);

  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_TIMEOUT_MS) {
    delay(100);
  }
  return WiFi.status() == WL_CONNECTED;
}

ServerPlan fetchServerPlan(int rssi) {
  ServerPlan plan;
  HTTPClient http;
  http.begin(String(SERVER_BASE) + "/cameras/config");
  http.setTimeout(5000);
  http.addHeader("X-Camera-ID", CAM_ID);
  http.addHeader("X-RSSI", String(rssi));

  int code = http.GET();
  if (code != 200) {
    Serial.printf("GET /cameras/config failed: %d\n", code);
    http.end();
    return plan;
  }

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, http.getString());
  http.end();

  if (err) {
    Serial.printf("Config JSON error: %s\n", err.c_str());
    return plan;
  }

  plan.ok            = true;
  plan.shouldCapture = doc["capture"]   | true;
  plan.sleepSec      = doc["sleep_sec"] | FALLBACK_SLEEP_SEC;

  JsonObject c       = doc["camera"];
  plan.cam.framesize = c["framesize"] | 10;
  plan.cam.quality   = c["quality"]   | 12;
  plan.cam.aec       = c["aec"]       | 1;
  plan.cam.awb       = c["awb"]       | 1;
  plan.cam.vflip     = c["vflip"]     | 0;
  plan.cam.hmirror   = c["hmirror"]   | 0;
  return plan;
}

int uploadFrame(camera_fb_t* fb, int rssi, int defaultSleepSec) {
  HTTPClient http;
  http.begin(String(SERVER_BASE) + "/cameras/upload");
  http.setTimeout(10000);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("X-Camera-ID", CAM_ID);
  http.addHeader("X-RSSI", String(rssi));

  int code = http.POST(fb->buf, fb->len);
  int nextSleep = defaultSleepSec;

  if (code == 200) {
    JsonDocument res;
    if (!deserializeJson(res, http.getString())) {
      nextSleep = res["sleep_sec"] | defaultSleepSec;
      Serial.printf("Upload OK: %s (%d bytes)\n", res["file"] | "unknown", res["bytes"] | 0);
    }
  } else {
    Serial.printf("POST /cameras/upload failed: %d\n", code);
  }

  http.end();
  return nextSleep;
}