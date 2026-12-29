import json
from pathlib import Path

STORAGE_ROOT = Path("/mnt/external_pendrive/timelapse")
CONFIG_PATH = Path("/home/rpi0/timelapse/config.json")

MIN_FREE_MB = 500
MQTT_HOST = "127.0.0.1"
MQTT_PORT = 1883


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text())