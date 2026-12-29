import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.mqtt_bus import MqttBus


class StorageManager:
    def __init__(self, root: Path, min_free_mb: int, bus: MqttBus):
        self._root = root
        self._min_free_mb = min_free_mb
        self._bus = bus
        self._disk_alert_active = False
        self._latest: dict[str, Path] = {}

    def has_space(self) -> bool:
        free_mb = shutil.disk_usage(self._root).free / (1024 * 1024)
        if free_mb < self._min_free_mb:
            if not self._disk_alert_active:
                self._disk_alert_active = True
                self._bus.emit_alert("system", "CRITICAL", "DISK_LOW", f"USB drive low: {free_mb:.0f} MB free.")
            return False

        if self._disk_alert_active:
            self._disk_alert_active = False
            self._bus.emit_alert("system", "RESOLVED", "DISK_OK", f"USB space recovered: {free_mb:.0f} MB free.")
        return True

    def save_frame(self, cam_id: str, now: datetime, data: bytes) -> str:
        cam_dir = self._root / cam_id
        cam_dir.mkdir(parents=True, exist_ok=True)
        filename = now.strftime("%Y%m%d_%H%M%S.jpg")
        frame_path = cam_dir / filename
        frame_path.write_bytes(data)
        self._latest[cam_id] = frame_path
        return filename

    def get_latest_frame(self, cam_id: str) -> Optional[Path]:
        cached = self._latest.get(cam_id)
        if cached and cached.is_file():
            return cached

        cam_dir = self._root / cam_id
        if not cam_dir.is_dir():
            return None

        latest = max(cam_dir.glob("*.jpg"), default=None)
        if latest:
            self._latest[cam_id] = latest
        return latest