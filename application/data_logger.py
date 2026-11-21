import csv
import json
import time
import uuid
from pathlib import Path

import paho.mqtt.client as mqtt

BROKER   = "127.0.0.1"   # local Mosquitto
PORT     = 1883
LOG_FILE = Path(__file__).resolve().parent.parent / "logs" / "readings.csv"

WOKWI_S1_TEMP = "coldchain/lab-7b39f2/zoneA/S1/temperature"

NODE_ZONES = {
    "S1": "zoneA", "S2": "zoneA",
    "S3": "zoneB", "S4": "zoneB",
    "S5": "zoneC", "S6": "zoneC",
}


def _make_client():
    cid = "logger_" + uuid.uuid4().hex[:8]
    if hasattr(mqtt, "CallbackAPIVersion"):
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=cid)
    return mqtt.Client(client_id=cid)


class DataLogger:
    # FIX: entire file was wrongly replaced by a copy of an old main.py.
    # This is now the correct DataLogger that subscribes to MQTT and
    # appends readings to a CSV file.

    def __init__(self):
        self.log_file = LOG_FILE
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        if not self.log_file.exists():
            with self.log_file.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([
                    "timestamp", "node", "zone",
                    "temp", "hum", "event"
                ])

        self.client = _make_client()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(min_delay=1, max_delay=10)
        self.client.connect(BROKER, PORT, keepalive=60)
        print(f"[DataLogger] Writing readings to {self.log_file}")

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code != 0:
            print(f"[DataLogger] MQTT connection refused: {reason_code}")
            return
        client.subscribe("coldchain/+/+/temperature", qos=0)
        client.subscribe(WOKWI_S1_TEMP, qos=0)
        client.subscribe("coldchain/alerts/#", qos=0)

    def _on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload)
        except Exception:
            return

        if not isinstance(data, dict):
            return

        is_temp  = msg.topic.endswith("/temperature")
        is_alert = msg.topic.startswith("coldchain/alerts/")

        if not is_temp and not is_alert:
            return

        # For temperature messages validate the node
        if is_temp:
            node = data.get("node")
            if node not in NODE_ZONES:
                return
            if node == "S1" and not data.get("controller"):
                return

        event = (
            "breach"  if "/breach"  in msg.topic else
            "recover" if "/recover" in msg.topic else
            "reading"
        )

        with self.log_file.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                time.strftime("%Y-%m-%d %H:%M:%S"),
                data.get("node", ""),
                data.get("zone", ""),
                data.get("temp", ""),
                data.get("hum",  ""),
                event
            ])

    def start(self):
        self.client.loop_forever()

    def stop(self):
        self.client.disconnect()
        self.client.loop_stop()