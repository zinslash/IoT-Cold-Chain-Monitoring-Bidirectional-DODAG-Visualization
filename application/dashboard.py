import json
import os
import time
import uuid

import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"   # local Mosquitto — was "broker.hivemq.com"
PORT   = 1883

WOKWI_S1_TEMP = "coldchain/lab-7b39f2/zoneA/S1/temperature"


def _make_client():
    cid = "dashboard_" + uuid.uuid4().hex[:8]
    if hasattr(mqtt, "CallbackAPIVersion"):
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=cid)
    return mqtt.Client(client_id=cid)


class Dashboard:
    def __init__(self):
        self.readings = {}
        self.alerts   = []

        self.client = _make_client()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_msg
        self.client.reconnect_delay_set(min_delay=1, max_delay=10)
        self.client.connect(BROKER, PORT, keepalive=60)

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code != 0:
            print(f"[Dashboard] MQTT connection refused: {reason_code}")
            return
        client.subscribe("coldchain/+/+/temperature", qos=0)
        client.subscribe(WOKWI_S1_TEMP,               qos=0)
        client.subscribe("coldchain/alerts/#",         qos=0)
        client.subscribe("coldchain/+/+/status",       qos=0)

    def _on_msg(self, client, userdata, msg):
        topic = msg.topic
        try:
            data = json.loads(msg.payload)
        except Exception:
            data = msg.payload.decode()

        if "/temperature" in topic:
            node = data.get("node", "?") if isinstance(data, dict) else "?"
            if isinstance(data, dict):
                self.readings[node] = data

        elif "/alerts/breach" in topic:
            if isinstance(data, dict):
                self.alerts.append(
                    f"BREACH  {data.get('zone')} {data.get('node')} "
                    f"{data.get('temp')}°C [{data.get('type')}]"
                )
                self.alerts = self.alerts[-5:]

        elif "/alerts/recover" in topic:
            if isinstance(data, dict):
                self.alerts.append(
                    f"RECOVER {data.get('zone')} back in range after "
                    f"{data.get('duration_s')}s"
                )
                self.alerts = self.alerts[-5:]

    def _print(self):
        os.system("cls" if os.name == "nt" else "clear")
        print("╔══════════════════════════════════════════════════════╗")
        print("║      COLD CHAIN TEMPERATURE REGULATOR — LIVE        ║")
        print("╠══════════╦══════════╦══════╦════════╦═══════════════╣")
        print("║  Node    ║  Zone    ║ Temp ║  Hum   ║  Status       ║")
        print("╠══════════╬══════════╬══════╬════════╬═══════════════╣")

        zones = {
            "S1": "A Freezer", "S2": "A Freezer",
            "S3": "B Chiller", "S4": "B Chiller",
            "S5": "C Dock",    "S6": "C Dock"
        }
        safe = {
            "zoneA": (-25, -15),
            "zoneB": (0, 5),
            "zoneC": (2, 8)
        }

        for node in ["S1", "S2", "S3", "S4", "S5", "S6"]:
            d  = self.readings.get(node, {})
            t  = d.get("temp", "--")
            h  = d.get("hum",  "--")
            z  = d.get("zone", "")
            lo, hi = safe.get(z, (0, 100))

            if t == "--":
                st = "offline"
            # FIX: original had a syntax error: `elif isinstance(t,float) and (t<lo or t>hi):`
            # was written as `(thi)` — missing `or t>` — so breach was never shown
            elif isinstance(t, (int, float)) and (t < lo or t > hi):
                st = "!! BREACH"
            else:
                st = "ok"

            print(
                f"║  {node:<8}║  {zones.get(node, ''):<8}║"
                f" {str(t):<4} ║  {str(h):<5} ║  {st:<13}║"
            )

        print("╠══════════╩══════════╩══════╩════════╩═══════════════╣")
        print("║  ALERTS                                               ║")
        for a in (self.alerts or ["none"]):
            print(f"║  {a[:52]:<52}║")
        print("╚══════════════════════════════════════════════════════╝")

    def start(self):
        self.client.loop_start()
        while True:
            self._print()
            time.sleep(5)

    def stop(self):
        self.client.disconnect()
        self.client.loop_stop()