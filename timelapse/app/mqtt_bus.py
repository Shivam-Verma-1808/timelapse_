import json
from datetime import datetime
import paho.mqtt.client as mqtt


class MqttBus:
    def __init__(self, host: str, port: int, client_id: str = "timelapse-receiver"):
        self.host = host
        self.port = port
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)

    def start(self) -> None:
        self._client.connect_async(self.host, self.port, keepalive=60)
        self._client.loop_start()

    def stop(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()

    def publish(self, topic: str, payload: dict, retain: bool = False) -> None:
        try:
            self._client.publish(topic, json.dumps(payload), qos=1, retain=retain)
        except Exception:
            pass  # Never block HTTP ingestion if broker blips

    def emit_alert(self, source: str, severity: str, code: str, message: str) -> None:
        self.publish(
            f"plant/alerts/{source}",
            {
                "severity": severity,
                "code": code,
                "source": source,
                "message": message,
                "ts": datetime.now().isoformat(timespec="seconds"),
            },
            retain=False,
        )