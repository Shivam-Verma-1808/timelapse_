import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from app.mqtt_bus import MqttBus


@dataclass
class CameraState:
    last_seen: datetime
    expected_next: datetime
    overdue: bool = False
    dark_streak: int = 0


class CameraWatchdog:
    def __init__(self, bus: MqttBus):
        self._bus = bus
        self._states: dict[str, CameraState] = {}

    def record_checkin(
        self, cam_id: str, now: datetime, sleep_sec: int, grace_sec: int, rssi: Optional[int]
    ) -> None:
        prev = self._states.get(cam_id)
        if prev and prev.overdue:
            self._bus.emit_alert(cam_id, "RESOLVED", "CAMERA_RECOVERED", f"{cam_id} is back online.")

        expected_next = now + timedelta(seconds=sleep_sec + grace_sec)
        self._states[cam_id] = CameraState(
            last_seen=now,
            expected_next=expected_next,
            overdue=False,
            dark_streak=prev.dark_streak if prev else 0,
        )
        self._bus.publish(
            f"plant/status/{cam_id}",
            {
                "state": "SLEEPING",
                "last_seen": now.isoformat(timespec="seconds"),
                "expected_next": expected_next.isoformat(timespec="seconds"),
                "rssi": rssi,
            },
            retain=True,
        )

    def record_dark_frame(self, cam_id: str) -> None:
        st = self._states.get(cam_id)
        if not st:
            return
        st.dark_streak += 1
        if st.dark_streak == 3:
            self._bus.emit_alert(
                cam_id, "WARN", "DARK_FRAME_STREAK", "3 consecutive dark/corrupt frames dropped."
            )

    def reset_dark_streak(self, cam_id: str) -> None:
        if cam_id in self._states:
            self._states[cam_id].dark_streak = 0

    async def run_loop(self) -> None:
        while True:
            await asyncio.sleep(60)
            now = datetime.now()
            for cam_id, st in list(self._states.items()):
                if not st.overdue and now > st.expected_next:
                    st.overdue = True
                    late_sec = int((now - st.expected_next).total_seconds())
                    self._bus.emit_alert(
                        cam_id,
                        "CRITICAL",
                        "MISSED_WAKE",
                        f"{cam_id} missed wake window (last seen {st.last_seen.strftime('%H:%M:%S')}, {late_sec}s overdue).",
                    )
                    self._bus.publish(
                        f"plant/status/{cam_id}",
                        {"state": "OFFLINE", "last_seen": st.last_seen.isoformat(timespec="seconds")},
                        retain=True,
                    )