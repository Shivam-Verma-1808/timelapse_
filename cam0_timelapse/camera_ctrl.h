//Encapsulates the OV2640 sensor setup and cold-boot warm-up.


#pragma once
#include "esp_camera.h"
#include "config.h"

struct CameraParams {
  int framesize = 10;   // 10 = UXGA (1600x1200)
  int quality   = 12;
  int aec       = 1;
  int awb       = 1;
  int vflip     = 0;
  int hmirror   = 0;
};

bool initCamera(const CameraParams& p) {
  camera_config_t cfg = {};
  cfg.ledc_channel = LEDC_CHANNEL_0;
  cfg.ledc_timer   = LEDC_TIMER_0;
  cfg.pin_d0       = Y2_GPIO_NUM;
  cfg.pin_d1       = Y3_GPIO_NUM;
  cfg.pin_d2       = Y4_GPIO_NUM;
  cfg.pin_d3       = Y5_GPIO_NUM;
  cfg.pin_d4       = Y6_GPIO_NUM;
  cfg.pin_d5       = Y7_GPIO_NUM;
  cfg.pin_d6       = Y8_GPIO_NUM;
  cfg.pin_d7       = Y9_GPIO_NUM;
  cfg.pin_xclk     = XCLK_GPIO_NUM;
  cfg.pin_pclk     = PCLK_GPIO_NUM;
  cfg.pin_vsync    = VSYNC_GPIO_NUM;
  cfg.pin_href     = HREF_GPIO_NUM;
  cfg.pin_sccb_sda = SIOD_GPIO_NUM;
  cfg.pin_sccb_scl = SIOC_GPIO_NUM;
  cfg.pin_pwdn     = PWDN_GPIO_NUM;
  cfg.pin_reset    = RESET_GPIO_NUM;
  cfg.xclk_freq_hz = 20000000;
  cfg.pixel_format = PIXFORMAT_JPEG;
  cfg.frame_size   = (framesize_t)p.framesize;
  cfg.jpeg_quality = p.quality;
  cfg.fb_count     = 1;
  cfg.grab_mode    = CAMERA_GRAB_LATEST;

  if (esp_camera_init(&cfg) != ESP_OK) {
    Serial.println("Camera init failed!");
    return false;
  }

  if (sensor_t* s = esp_camera_sensor_get()) {
    s->set_exposure_ctrl(s, p.aec);
    s->set_whitebal(s, p.awb);
    s->set_vflip(s, p.vflip);
    s->set_hmirror(s, p.hmirror);
  }

  // Discard 2 dummy frames so AEC/AWB stabilizes after cold boot
  for (int i = 0; i < 2; i++) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (fb) esp_camera_fb_return(fb);
    delay(250);
  }
  return true;
}