import re
from datetime import datetime, timedelta
from typing import Optional

from fastapi.responses import FileResponse
from fastapi import APIRouter, Header, HTTPException, Request

from app.config import load_config

router = APIRouter(prefix="/cameras", tags=["cameras"])

CAM_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")
MIN_JPEG_BYTES = 6000


def validate_cam_id(cam_id: str) -> str:
    if not CAM_ID_PATTERN.match(cam_id):
        raise HTTPException(status_code=400, detail="Invalid X-Camera-ID")
    return cam_id


def get_merged_camera_config(cam_id: str, cam_cfg: dict) -> dict:
    default = cam_cfg.get("default", {})
    override = cam_cfg.get("overrides", {}).get(cam_id, {})
    return {**default, **override}


def calc_schedule(now: datetime, sched: dict) -> tuple[bool, int]:
    """Returns (should_capture, sleep_sec)."""
    if sched.get("tune_mode", False):
        return True, int(sched.get("tune_sleep_sec", 15))

    start_today = now.replace(hour=sched["day_start_hour"], minute=0, second=0, microsecond=0)
    end_today = now.replace(hour=sched["day_end_hour"], minute=sched["day_end_min"], second=0, microsecond=0)
    max_night = int(sched.get("night_max_sleep_sec", 3600))

    if now < start_today:
        sec_until_day = int((start_today - now).total_seconds())
        return False, max(min(sec_until_day, max_night), 10)

    if now >= end_today:
        sec_until_day = int(((start_today + timedelta(days=1)) - now).total_seconds())
        return False, max(min(sec_until_day, max_night), 10)

    interval = int(sched.get("interval_min", 10))
    delta_min = interval - (now.minute % interval)
    next_wake = (now + timedelta(minutes=delta_min)).replace(second=0, microsecond=0)
    sleep_sec = int((next_wake - now).total_seconds())
    return True, max(sleep_sec, 10)


@router.get("/config")
async def get_camera_config(
    request: Request,
    x_camera_id: str = Header(..., alias="X-Camera-ID"),
    x_rssi: Optional[int] = Header(None, alias="X-RSSI"),
):
    cam_id = validate_cam_id(x_camera_id)
    cam_cfg = load_config()["cameras"]
    sched = cam_cfg["schedule"]
    now = datetime.now()

    should_capture, sleep_sec = calc_schedule(now, sched)
    request.app.state.watchdog.record_checkin(
        cam_id, now, sleep_sec, sched.get("wake_grace_sec", 120), x_rssi
    )

    return {
        "capture": should_capture,
        "sleep_sec": sleep_sec,
        "camera": get_merged_camera_config(cam_id, cam_cfg),
    }


@router.post("/upload")
async def upload_camera_frame(
    request: Request,
    x_camera_id: str = Header(..., alias="X-Camera-ID"),
    x_rssi: Optional[int] = Header(None, alias="X-RSSI"),
):
    cam_id = validate_cam_id(x_camera_id)
    cam_cfg = load_config()["cameras"]
    sched = cam_cfg["schedule"]
    now = datetime.now()

    _, sleep_sec = calc_schedule(now, sched)
    request.app.state.watchdog.record_checkin(
        cam_id, now, sleep_sec, sched.get("wake_grace_sec", 120), x_rssi
    )

    if not request.app.state.storage.has_space():
        return {"status": "disk_full", "sleep_sec": sleep_sec}

    body = await request.body()
    if len(body) < MIN_JPEG_BYTES:
        request.app.state.watchdog.record_dark_frame(cam_id)
        return {"status": "dropped_dark_frame", "bytes": len(body), "sleep_sec": sleep_sec}

    request.app.state.watchdog.reset_dark_streak(cam_id)
    filename = request.app.state.storage.save_frame(cam_id, now, body)

    request.app.state.bus.publish(
        "plant/events/capture",
        {
            "cam_id": cam_id,
            "file": filename,
            "bytes": len(body),
            "rssi": x_rssi,
            "ts": now.isoformat(timespec="seconds"),
        },
    )
    return {
        "status": "saved",
        "cam_id": cam_id,
        "file": filename,
        "bytes": len(body),
        "sleep_sec": sleep_sec,
    }


@router.get("/latest/{cam_id}")
async def get_latest_camera_frame(cam_id: str, request: Request):
    cam_id = validate_cam_id(cam_id)
    latest = request.app.state.storage.get_latest_frame(cam_id)
    if latest is None:
        raise HTTPException(status_code=404, detail=f"No frames found for {cam_id}")

    return FileResponse(
        path=latest,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "X-Frame-Name": latest.name,
        },
    )