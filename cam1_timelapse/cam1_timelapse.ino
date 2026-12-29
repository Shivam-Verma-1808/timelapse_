//The main entry point—no JSON parsing, no pin macros, no HTTP boilerplate.


#include "config.h"
#include "camera_ctrl.h"
#include "api_client.h"

RTC_DATA_ATTR int bootCount = 0;

void goToSleep(int seconds) {
  if (seconds < 10) seconds = 10;
  Serial.printf("Sleeping for %d seconds...\n", seconds);
  Serial.flush();
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  esp_sleep_enable_timer_wakeup((uint64_t)seconds * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  pinMode(FLASH_GPIO, OUTPUT);
  digitalWrite(FLASH_GPIO, LOW);

  Serial.begin(115200);
  Serial.printf("\n[%s] Boot #%d\n", CAM_ID, ++bootCount);

  if (!connectWiFi()) {
    Serial.println("Wi-Fi connect failed.");
    goToSleep(FALLBACK_SLEEP_SEC);
  }

  int rssi = WiFi.RSSI();
  Serial.printf("Wi-Fi OK (%s, RSSI %d dBm)\n", WiFi.localIP().toString().c_str(), rssi);

  ServerPlan plan = fetchServerPlan(rssi);
  if (!plan.ok) {
    goToSleep(FALLBACK_SLEEP_SEC);
  }

  if (!plan.shouldCapture) {
    Serial.println("Night/idle check-in complete. Skipping camera.");
    goToSleep(plan.sleepSec);
  }

  if (!initCamera(plan.cam)) {
    goToSleep(FALLBACK_SLEEP_SEC);
  }

  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Frame capture failed!");
    goToSleep(FALLBACK_SLEEP_SEC);
  }

  int nextSleep = uploadFrame(fb, rssi, plan.sleepSec);
  esp_camera_fb_return(fb);
  goToSleep(nextSleep);
}

void loop() {
  // Never reached in deep sleep
}