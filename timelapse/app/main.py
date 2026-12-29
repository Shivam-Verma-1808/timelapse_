import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import MIN_FREE_MB, MQTT_HOST, MQTT_PORT, STORAGE_ROOT
from app.mqtt_bus import MqttBus
from app.routers import cameras
from app.storage import StorageManager
from app.watchdog import CameraWatchdog


@asynccontextmanager
async def lifespan(app: FastAPI):
    bus = MqttBus(MQTT_HOST, MQTT_PORT)
    watchdog = CameraWatchdog(bus)
    storage = StorageManager(STORAGE_ROOT, MIN_FREE_MB, bus)

    app.state.bus = bus
    app.state.watchdog = watchdog
    app.state.storage = storage

    bus.start()
    task = asyncio.create_task(watchdog.run_loop())
    yield
    task.cancel()
    bus.stop()


app = FastAPI(title="Plant Timelapse Hub", lifespan=lifespan)
app.include_router(cameras.router)