import json
import time
import uuid

import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"   # local Mosquitto — was "broker.hivemq.com"
PORT   = 1883

WOKWI_S1_TEMP = "coldchain/lab-7b39f2/zoneA/S1/temperature"

THRESHOLDS = {
    "zoneA": {"lo": -25, "hi": -15, "opt": -18},
    "zoneB": {"lo":   0, "hi":   5, "opt":   2},
    "zoneC": {"lo":   2, "hi":   8, "opt":   5},
}

NODE_ZONES = {
    "S1": "zoneA", "S2": "zoneA",
    "S3": "zoneB", "S4": "zoneB",
    "S5": "zoneC", "S6": "zoneC",
}


def _make_client():
    cid = "alert_engine_" + uuid.uuid4().hex[:8]
    if hasattr(mqtt, "CallbackAPIVersion"):
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=cid)
    return mqtt.Client(client_id=cid)


class AlertEngine:
    def __init__(self):
        # FIX: track breach per-node, not per-zone
        # (old code tracked per-zone so two nodes in same zone
        #  would suppress each other's alerts)
        self.active = {}   # node_id -> {"kind", "start"}

        self.client = _make_client()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(min_delay=1, max_delay=10)
        self.client.connect(BROKER, PORT, keepalive=60)
        print("[AlertEngine] Monitoring Wokwi S1 and Python S2-S6")

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code != 0:
            print(f"[AlertEngine] MQTT connection refused: {reason_code}")
            return
        # Subscribe to Python sensors (S2-S6)
        client.subscribe("coldchain/+/+/temperature", qos=0)
        # Subscribe to Wokwi S1 separately (different topic structure)
        client.subscribe(WOKWI_S1_TEMP, qos=0)
        print("[AlertEngine] Subscribed to all temperature topics")

    def _on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload)
        except Exception:
            return

        node = data.get("node")
        zone = data.get("zone")
        temp = data.get("temp")

        if node not in NODE_ZONES or zone not in THRESHOLDS:
            return
        if not isinstance(temp, (int, float)):
            return

        # S1 must have controller flag
        if node == "S1" and not data.get("controller"):
            return

        cfg = THRESHOLDS[zone]
        lo, hi = cfg["lo"], cfg["hi"]
        previous = self.active.get(node)

        if temp > hi:
            kind = "cooling"
        elif temp < lo:
            kind = "heating"
        else:
            kind = None

        if kind is None:
            if previous:
                dur = round(time.time() - previous["start"], 1)
                prev_kind = previous["kind"]
                self.active.pop(node, None)
                # Only send control:OFF for Python sensors (not S1)
                if node != "S1":
                    self.client.publish(
                        f"coldchain/control/{prev_kind}/{zone}",
                        f"{prev_kind}:OFF", qos=1
                    )
                self.client.publish(
                    "coldchain/alerts/recover",
                    json.dumps({
                        "node": node, "zone": zone,
                        "temp": temp, "duration_s": dur,
                        "ts": int(time.time())
                    }),
                    qos=1
                )
                print(f"[RECOVER] {node} ({zone}) safe again after {dur}s")
            return

        # Already in breach of same kind — skip
        if previous and previous["kind"] == kind:
            return

        # Kind changed — cancel previous control command
        if previous and previous["kind"] != kind and node != "S1":
            self.client.publish(
                f"coldchain/control/{previous['kind']}/{zone}",
                f"{previous['kind']}:OFF", qos=1
            )

        self.active[node] = {"kind": kind, "start": time.time()}

        self.client.publish(
            "coldchain/alerts/breach",
            json.dumps({
                "node": node, "zone": zone,
                "temp": temp, "type": kind.upper(),
                "range": [cfg["lo"], cfg["hi"]],
                "optimum": cfg["opt"],
                "ts": int(time.time())
            }),
            qos=1
        )

        # Only send control commands for Python sensors (not S1 — ESP32 self-regulates)
        if node != "S1":
            self.client.publish(
                f"coldchain/control/{kind}/{zone}",
                f"{kind}:ON", qos=1
            )

        print(f"[ALERT] {node} ({zone}): {temp}°C — {kind.upper()} triggered")

    def start(self):
        self.client.loop_forever()

    def stop(self):
        self.client.disconnect()
        self.client.loop_stop()