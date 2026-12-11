[README.md](https://github.com/user-attachments/files/36233907/README.md)
# ❄️ FrostRoute

### IoT Cold-Chain Monitoring & Bidirectional DODAG Visualization

**FrostRoute** is an educational, end-to-end cold-chain monitoring and temperature-control system built with **Python, MQTT, Mosquitto, ESP32 (Wokwi), and a real-time web dashboard**. It monitors six simulated sensor nodes across three temperature zones, identifies threshold breaches, and lets a user control the ESP32 freezer node remotely with acknowledgement-based MQTT commands.

The dashboard also animates **upward and downward DODAG-style communication**, illustrating how sensor reports, control requests, and responses travel between nodes, zone routers, and a root.

**Tech stack:** Python · Paho MQTT · Eclipse Mosquitto · ESP32 · Wokwi · PlatformIO · HTML/CSS/JavaScript · Flask

> **Project scope:** A local, simulation-based IoT prototype for learning and demonstration. The DODAG view is a logical routing visualization driven by MQTT events; it does **not** implement an actual multi-hop RPL network. Temperature limits are demonstration settings, not calibrated storage compliance guarantees.

## ✨ Key features

- **Six-node monitoring:** S1 runs on a Wokwi ESP32 with DHT22 input; S2–S6 are Python sensor simulations.
- **Three storage zones:** Freezer, chiller, and loading dock, each with independent safe-temperature thresholds.
- **Real-time dashboard:** Live temperature/humidity values, online/offline states, zone statistics, trends, and MQTT activity.
- **Remote S1 regulation:** Set a target from **−25°C to −15°C** and select **Auto, Heat, Cool, or Stop**.
- **Verified command acknowledgement:** The dashboard confirms a command only when the ESP32 returns a matching `request_id`, mode, target, and success flag.
- **Threshold alerts:** Detects out-of-range readings, recovery events, and simulated cooling/heating actions.
- **Bidirectional DODAG animation:** Upward telemetry, downward control commands, and returning acknowledgements, with direction filters and a demo mode.
- **Data logging:** Saves sensor readings and events to CSV for later analysis.
- **Optional REST API:** Flask endpoints expose S1 controller health, telemetry, and control.

## 🧊 Monitored zones

| Zone | Purpose | Nodes | Demonstration safe range |
| --- | --- | --- | --- |
| **A** | Freezer | S1 (ESP32), S2 (Python) | −25°C to −15°C |
| **B** | Chiller | S3, S4 (Python) | 0°C to 5°C |
| **C** | Loading dock | S5, S6 (Python) | 2°C to 8°C |

S1's Wokwi DHT22 provides ambient sensor input; the ESP32 firmware also simulates the controlled freezer temperature. The two values are not necessarily the same.

## 🏗️ System architecture

```mermaid
flowchart TB
    UI["Web Dashboard<br/>HTML / CSS / JavaScript"]
    API["Optional Flask API<br/>Port 8765"]
    BROKER["Local Mosquitto MQTT Broker<br/>TCP 1883 / WebSocket 9001"]
    ESP["Wokwi ESP32 + DHT22<br/>S1 — Freezer"]
    PY["Python Sensor Simulator<br/>S2–S6"]
    LOG["CSV Logs / Alert Engine"]
    DODAG["Logical Bidirectional<br/>DODAG Animation"]

    UI <-->|"MQTT over WebSocket"| BROKER
    API <-->|"MQTT"| BROKER
    ESP <-->|"Telemetry / Commands / ACK"| BROKER
    PY <-->|"Telemetry / Control"| BROKER
    BROKER --> LOG
    UI --> DODAG
```

**Data flow:** Sensors publish readings → Mosquitto distributes events → dashboard updates in real time. When a user changes S1's target or mode, the dashboard publishes a command → ESP32 applies it and publishes a response → dashboard checks the acknowledgement before displaying confirmation.

### 🌐 DODAG visualization

```text
                 Root (Rank 1)
               /       |       \
       Router A      Router B      Router C     (Rank 2)
        /   \          /   \          /   \
       S1   S2        S3   S4        S5   S6    (Rank 3)
```

- **Upward:** `Sensor → Zone Router → Root` (live telemetry events).
- **Downward:** `Root → Zone Router → Sensor` (control events and a visual-only demo).
- **Response:** `S1 → Router A → Root` (successful ESP32 acknowledgement).

The animated hops illustrate an RPL-style DODAG concept. The actual application exchanges MQTT messages through the broker rather than forwarding them through physical RPL routers.

## 📁 Repository structure

```text
cold_chain/
├── index.html                    # Real-time dashboard and DODAG animation
├── main.py                       # S2–S6 simulation, alerts, CSV logging
├── temperature_control_server.py # Optional S1 Flask REST API
├── mosquitto.conf                # Local MQTT and WebSocket listeners
├── mosquitto-local.conf          # Additional local broker configuration
├── sensors/                      # Sensor node and zone modules
├── application/                  # Supporting application modules
├── rpl/                          # Routing / DODAG-related modules
├── broker/                       # Broker-related files
├── ColdChain_ESP32/
│   ├── src/main.cpp              # ESP32 controller firmware
│   ├── diagram.json              # Wokwi circuit and wiring
│   ├── platformio.ini            # PlatformIO board and dependencies
│   └── wokwi.toml                # Wokwi firmware configuration
└── README.md
```

**Note:** The current `main.py` starts S2–S6 itself. Do not launch duplicate sensor publishers from the zone modules at the same time. Generated `.pio` firmware, virtual environments, and CSV logs do not need to be committed.

## 🛠️ Prerequisites

- Windows with **VS Code** and **Python 3**
- [Eclipse Mosquitto](https://mosquitto.org/download/) installed (including its WebSocket listener support)
- **PlatformIO IDE** extension for VS Code
- **Wokwi Simulator** extension for VS Code, with its required activation/license setup
- A modern browser

### 1. Clone and install Python dependencies

Open PowerShell in the folder where you want the project:

```powershell
git clone https://github.com/zinslash/cold_chain.git
cd cold_chain
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install paho-mqtt flask
```

Optional Python DODAG plotting support:

```powershell
python -m pip install networkx matplotlib
```

### 2. Start Mosquitto — Terminal 1

If Mosquitto is already running as a Windows service, stop that service **from an Administrator PowerShell window** before launching this project's configuration:

```powershell
Stop-Service -Name mosquitto
```

Then, from the repository root in a normal terminal:

```powershell
& "C:\Program Files\mosquitto\mosquitto.exe" -c ".\mosquitto.conf" -v
```

The configuration should expose **MQTT on 1883** and **MQTT over WebSockets on 9001**. Keep this terminal open.

> **Security:** The supplied broker configuration allows anonymous access for local development and binds TCP 1883 to all interfaces. Restrict that port with Windows Firewall; do not expose it to an untrusted network or the public internet.

### 3. Start Python sensors — Terminal 2

From the repository root:

```powershell
python -u main.py
```

This simulates **S2–S6** and publishes temperature/humidity updates approximately every five seconds. S1 is provided separately by Wokwi.

### 4. Serve the dashboard — Terminal 3

From the repository root:

```powershell
python -m http.server 5501 --bind 127.0.0.1
```

Open **http://127.0.0.1:5501/index.html** in your browser. This simple HTTP server avoids development live-reload issues caused by frequently changing CSV log files.

### 5. Start the optional S1 API — Terminal 4

```powershell
python -u temperature_control_server.py
```

- Health: **http://127.0.0.1:8765/health**
- S1 state: **http://127.0.0.1:8765/api/s1**

The dashboard communicates directly with Mosquitto; **Flask is optional**, not a prerequisite for displaying sensor readings.

### 6. Build the ESP32 firmware — PlatformIO

Open **`ColdChain_ESP32/`** as the PlatformIO project, then select **Project Tasks → esp32dev → Build**, or run:

```powershell
cd .\ColdChain_ESP32
pio run
```

A successful build produces:

```text
ColdChain_ESP32/.pio/build/esp32dev/firmware.bin
ColdChain_ESP32/.pio/build/esp32dev/firmware.elf
```

These files are intentionally generated locally and must be in the same ESP32 project directory referenced by `wokwi.toml`.

### 7. Launch Wokwi ESP32

In VS Code, run **Ctrl + Shift + P → Wokwi: Start Simulator** and select the `wokwi.toml` from the ESP32 folder you built.

The firmware uses the local Wokwi gateway hostname `host.wokwi.internal` with MQTT port `1883`. Once connected, S1 should publish temperature and controller state and appear online in the dashboard.

## 📡 MQTT topics and local ports

| Purpose | MQTT topic |
| --- | --- |
| S1 temperature | `coldchain/lab-7b39f2/zoneA/S1/temperature` |
| S1 availability | `coldchain/lab-7b39f2/zoneA/S1/status` |
| Dashboard → S1 command | `coldchain/lab-7b39f2/zoneA/S1/control/command` |
| S1 → Dashboard ACK/state | `coldchain/lab-7b39f2/zoneA/S1/control/state` |
| S2–S6 temperature | `coldchain/zone{A\|B\|C}/S{2..6}/temperature` |
| Breach alerts | `coldchain/alerts/breach` |
| Recovery alerts | `coldchain/alerts/recover` |

| Service | Address / port |
| --- | --- |
| Python MQTT client | `127.0.0.1:1883` |
| Wokwi ESP32 MQTT | `host.wokwi.internal:1883` |
| Browser MQTT WebSocket | `127.0.0.1:9001` |
| Dashboard webpage | `http://127.0.0.1:5501` |
| Optional Flask API | `http://127.0.0.1:8765` |

## 🎮 Demo walkthrough

1. Start Mosquitto, Python sensors, the dashboard, and Wokwi in that order.
2. Confirm the dashboard shows **six live nodes** and **CONTROLLER ONLINE** for S1.
3. Set S1's target to **−23°C**, then select **Cool**.
4. Check that the dashboard receives an acknowledgement such as `Wokwi confirmed COOL at -23.0°C` and displays updated readings.
5. Try **Heat**, **Auto**, and **Stop** with an appropriate target.
6. In the DODAG panel, switch among **Both**, **Upward**, and **Downward**. Use **Demo Downward** to illustrate a route without changing actual sensor values.
7. Trigger a simulated breach and inspect the alert events and zone status.

An ESP32 acknowledgement means the command was accepted; the simulated temperature may take additional update cycles to approach its target.

## 🔍 Troubleshooting

| Symptom | Check |
| --- | --- |
| `ERR_CONNECTION_REFUSED` on port 5501 | Start `python -m http.server 5501 --bind 127.0.0.1` in the repository root. |
| `LOCAL BROKER: RECONNECTING` | Verify Mosquitto's **9001 WebSocket** listener is running. |
| Dashboard online but no temperatures | Confirm `python -u main.py` is publishing and inspect `coldchain/#` with `mosquitto_sub`. |
| Wokwi cannot find `firmware.bin` | Build **the same `ColdChain_ESP32` folder** whose `wokwi.toml` is selected. |
| S1 offline but S2–S6 online | Check Wokwi's Serial Monitor, broker hostname, and S1 telemetry topic. |
| Control command times out | Verify the command and response use matching `request_id`, `mode`, and `target` values. |
| Dashboard refreshes repeatedly | Use the Python HTTP server on **5501** instead of a file-watching live server. |

Verify the two Mosquitto listeners in PowerShell:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 1883,9001 |
  Select-Object LocalAddress,LocalPort,OwningProcess
```

Both listeners should belong to the same Mosquitto process. To inspect published messages:

```powershell
& "C:\Program Files\mosquitto\mosquitto_sub.exe" -h 127.0.0.1 -p 1883 -t "coldchain/#" -v
```

## 🚀 Future improvements

- Deploy physical ESP32 and calibrated temperature probes.
- Implement an actual RPL/6LoWPAN multi-hop network to validate routing behavior.
- Add authenticated MQTT/TLS and secure device provisioning.
- Persist long-term history in a time-series database.
- Add automated tests, performance metrics, and notification integrations.

## 👩‍💻 Project repository

Developed as an IoT and networking simulation project. Source code: **[zinslash/cold_chain](https://github.com/zinslash/cold_chain)**.

---

*FrostRoute — keeping simulated cold-chain conditions visible, controllable, and explainable.*
