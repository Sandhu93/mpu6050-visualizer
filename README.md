# MPU6050 Real-Time Visualiser

Real-time 3D orientation visualisation of an **MPU6050** 6-axis IMU connected to an **ESP32**, streamed over USB-Serial and rendered with Python (PyQtGraph + OpenGL).

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Arduino](https://img.shields.io/badge/Arduino-ESP32-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

![MPU6050 Visualiser Output](image.png)

---

## Table of Contents

- [Features](#features)
- [Hardware Required](#hardware-required)
- [Wiring Diagram](#wiring-diagram)
- [Software Prerequisites](#software-prerequisites)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
  - [Step 1 — Flash the ESP32](#step-1--flash-the-esp32)
  - [Step 2 — Run the Python Visualiser](#step-2--run-the-python-visualiser)
- [How It Works](#how-it-works)
  - [ESP32 Firmware](#esp32-firmware-mpu6050_esp32ino)
  - [Python Visualiser](#python-visualiser-visualise_imupy)
  - [Serial Protocol](#serial-protocol)
- [Use Cases](#use-cases)
- [Future Add-ons & Roadmap](#future-add-ons--roadmap)
- [Known Limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- **3D orientation rendering** — a PCB-shaped mesh rotates in real time matching the physical sensor.
- **Live 2D plots** — Roll / Pitch / Yaw orientation angles and Accelerometer X / Y / Z graphed over a 200-sample sliding window.
- **Numeric readout** — instantaneous values for all 9 channels displayed in a fixed-width label.
- **Complementary filter** — fuses gyroscope and accelerometer data on the ESP32 to produce stable, low-latency orientation estimates.
- **Auto-reconnect** — if the serial port is lost (cable unplugged, Serial Monitor opened), the visualiser attempts to reconnect automatically.
- **~50 Hz update rate** — smooth enough for real-time feedback, light enough on CPU.

---

## Hardware Required

| Component | Typical Cost | Notes |
|-----------|-------------|-------|
| **ESP32** dev board (DevKitC, NodeMCU-32S, etc.) | ~₹500 / $5 | Any variant with USB-Serial (CP2102 or CH340) |
| **MPU6050** breakout board (GY-521) | ~₹150 / $2 | 6-axis: 3-axis accelerometer + 3-axis gyroscope |
| **4× jumper wires** | — | Female-to-female or male-to-female depending on headers |
| **Micro-USB / USB-C cable** | — | Data-capable (not charge-only) for ESP32 ↔ laptop |

> **Total hardware cost: under ₹700 / $8.**

---

## Wiring Diagram

```
  MPU6050 (GY-521)              ESP32
  ┌──────────────┐        ┌──────────────┐
  │     VCC ─────┼───────►│ 3.3V         │
  │     GND ─────┼───────►│ GND          │
  │     SDA ─────┼───────►│ GPIO 21      │
  │     SCL ─────┼───────►│ GPIO 22      │
  │     XDA      │        │              │
  │     XCL      │        │              │
  │     AD0      │        │              │
  │     INT      │        │              │
  └──────────────┘        └──────────────┘
```

> **Important:** Connect MPU6050 VCC to **3.3V**, not 5V. The ESP32 I2C lines are 3.3V logic. Most GY-521 boards include an onboard LDO regulator and work fine at 3.3V input.

---

## Software Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| **Arduino IDE** | 2.x recommended | Compile & upload the ESP32 firmware |
| **ESP32 Board Package** | Latest | Board definitions for Arduino IDE |
| **Python** | 3.8 or newer | Run the desktop visualiser |
| **pip** | Latest | Install Python dependencies |
| **USB-Serial driver** | CP2102 or CH340 | Depends on your ESP32 board's USB chip |

---

## Project Structure

```
mpu6050-visualizer/
├── mpu6050_esp32/
│   └── mpu6050_esp32.ino   # ESP32 Arduino firmware
├── visualise_imu.py         # Python real-time visualiser
├── requirements.txt         # Python dependencies
├── .gitignore
└── README.md
```

---

## Setup & Installation

### Step 1 — Flash the ESP32

1. **Install Arduino IDE** — download from [arduino.cc](https://www.arduino.cc/en/software).

2. **Add ESP32 board support:**
   - Go to **File → Preferences → Additional Board Manager URLs** and add:
     ```
     https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
     ```
   - Go to **Tools → Board → Boards Manager**, search for **esp32**, and click **Install**.

3. **Open the sketch:**
   - File → Open → navigate to `mpu6050_esp32/mpu6050_esp32.ino`.

4. **Configure the board:**
   - **Tools → Board** → select **ESP32 Dev Module** (or your specific variant).
   - **Tools → Port** → select the COM port where your ESP32 is connected.

5. **Upload** — click the Upload button (→ arrow).

6. **Verify output:**
   - Open **Tools → Serial Monitor**, set baud to **115200**.
   - You should see CSV lines streaming:
     ```
     0.12,-1.34,0.05,0.0012,-0.0034,1.0023,0.12,-0.45,0.03
     ```
   - **Close Serial Monitor before launching the Python visualiser** (only one program can hold the COM port at a time).

### Step 2 — Run the Python Visualiser

1. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux / macOS
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Launch the visualiser:**
   ```bash
   # Windows (replace COM4 with your actual port)
   python visualise_imu.py --port COM4

   # Linux
   python visualise_imu.py --port /dev/ttyUSB0

   # macOS
   python visualise_imu.py --port /dev/cu.usbserial-0001
   ```

4. **What you'll see:**
   - **Left panel** — a 3D PCB-shaped board rotating in real time to match the sensor's physical orientation.
   - **Right panel (top)** — a live scrolling graph of Roll, Pitch, and Yaw in degrees.
   - **Right panel (bottom)** — a live scrolling graph of Accelerometer X, Y, Z in g-force units.
   - **Numeric readout** — instantaneous values for all orientation and sensor channels.

> **Tip:** Find your COM port on Windows via **Device Manager → Ports (COM & LPT)**. On Linux, run `ls /dev/ttyUSB*` or `ls /dev/ttyACM*`.

---

## How It Works

### ESP32 Firmware (`mpu6050_esp32.ino`)

The firmware runs entirely on the ESP32 with no external libraries beyond `Wire.h`:

1. **I2C Initialization** — configures the MPU6050 at 400 kHz, wakes it from sleep mode, sets accelerometer to ±2g range (16384 LSB/g sensitivity) and gyroscope to ±250°/s (131 LSB/°/s).

2. **Register Read** — reads 14 bytes starting from register `0x3B` in a single burst: 6 bytes of accelerometer data, 2 bytes of temperature (discarded), and 6 bytes of gyroscope data.

3. **Unit Conversion** — raw 16-bit signed integers are converted to:
   - Acceleration in **g** (divide by 16384)
   - Angular velocity in **°/s** (divide by 131)

4. **Complementary Filter** — fuses gyro integration with accelerometer-based angle estimates:
   ```
   angle = 0.96 × (angle + gyro × dt) + 0.04 × accel_angle
   ```
   - The gyroscope provides smooth short-term response (but drifts).
   - The accelerometer provides a stable long-term reference (but is noisy and sensitive to vibration).
   - The 96/4 blend gives the best of both, with a time constant of ~0.5 seconds.
   - **Yaw** uses only gyro integration (no accelerometer reference for heading without a magnetometer).

5. **Serial Output** — sends a CSV line at ~50 Hz:
   ```
   roll, pitch, yaw, ax, ay, az, gx, gy, gz
   ```

### Python Visualiser (`visualise_imu.py`)

Built with **PyQt5** (GUI framework), **PyQtGraph** (2D plots + OpenGL 3D), and **pyserial**:

1. **Serial Reader** — reads all buffered lines from the serial port each frame, keeps only the most recent valid 9-field CSV line. This prevents backlog buildup and ensures the display always shows the latest data.

2. **Euler → Rotation Matrix** — converts Roll, Pitch, Yaw angles to a 4×4 rotation matrix using the ZYX (Tait-Bryan) convention, then applies it as a transform to the 3D mesh.

3. **3D Rendering** — a `GLMeshItem` box (2.0 × 1.0 × 0.3 units) is rendered with green top, dark green bottom, and grey sides to visually indicate orientation. Fixed RGB axis lines (red=X, green=Y, blue=Z) provide a world-frame reference.

4. **2D Plotting** — two `PlotWidget` instances show rolling 200-sample histories of orientation and acceleration, updated every 20 ms.

5. **Auto-Reconnect** — if a `SerialException` is caught (cable unplugged, port busy), the app attempts to reopen the port and shows a status message.

### Serial Protocol

| Field | Index | Unit | Range |
|-------|-------|------|-------|
| Roll  | 0 | degrees | -180 to +180 |
| Pitch | 1 | degrees | -90 to +90 |
| Yaw   | 2 | degrees | accumulating (drifts) |
| Ax    | 3 | g | -2 to +2 |
| Ay    | 4 | g | -2 to +2 |
| Az    | 5 | g | -2 to +2 |
| Gx    | 6 | °/s | -250 to +250 |
| Gy    | 7 | °/s | -250 to +250 |
| Gz    | 8 | °/s | -250 to +250 |

Baud rate: **115200**. Line terminator: `\r\n`. Encoding: ASCII.

---

## Use Cases

### Education & Learning
- **Embedded systems coursework** — teaches I2C communication, sensor registers, data conversion, and real-time streaming.
- **Signal processing labs** — experiment with complementary filters, Kalman filters, and sensor fusion algorithms with live visual feedback.
- **Physics demonstrations** — visualise rotation, angular velocity, and gravitational acceleration in classroom settings.

### Robotics & Drones
- **Drone attitude monitoring** — verify IMU orientation estimation before flight controller integration.
- **Robot arm joint sensing** — attach the sensor to a joint and visualise its range of motion.
- **Balancing robots** — debug PID controllers by observing real-time tilt angle response.

### Gaming & Motion Input
- **DIY motion controller** — use the sensor as a tilt/gesture input device for games or presentations.
- **Head tracking** — mount on a headset for rudimentary head-tracking in simulators.

### Health & Sports
- **Gait analysis prototype** — attach to a shoe or shin to study walking patterns.
- **Posture monitoring** — mount on the back to track spinal tilt in real time.
- **Rehabilitation tracking** — measure range of motion for physical therapy exercises.

### Industrial & IoT
- **Vibration monitoring** — detect machine vibration patterns from accelerometer data.
- **Tilt alarm** — trigger alerts when equipment exceeds safe tilt thresholds.
- **Structural health monitoring** — attach to bridges or buildings to record tilt over time.

---

## Future Add-ons & Roadmap

Here are extensions that can be built on top of this project:

### Sensor Upgrades
- **Magnetometer integration (MPU9250 / HMC5883L)** — add a 3-axis magnetometer for yaw-stable heading that doesn't drift, enabling a true 9-DOF AHRS.
- **BMP280 / BME280 barometer** — add altitude estimation via atmospheric pressure.
- **Multiple IMU fusion** — connect 2+ MPU6050 sensors (using AD0 pin to change I2C address) for multi-joint articulated body tracking.

### Algorithm Improvements
- **Kalman filter (EKF/UKF)** — replace the complementary filter with an Extended Kalman Filter for more accurate and adaptive orientation estimation.
- **Madgwick / Mahony AHRS filter** — well-known computationally efficient algorithms optimised for IMUs, widely used in drones.
- **Gyroscope auto-calibration** — average gyro readings during the first N seconds of startup and subtract bias automatically.
- **Accelerometer calibration** — implement 6-point tumble calibration to correct for scale factor and cross-axis errors.

### Connectivity
- **Wi-Fi / WebSocket streaming** — use the ESP32's Wi-Fi to stream data wirelessly instead of USB, enabling untethered operation.
- **Bluetooth Low Energy (BLE)** — stream data to a phone app or laptop over BLE for portable setups.
- **MQTT publishing** — send sensor data to an MQTT broker for IoT dashboards (Grafana, Node-RED, Home Assistant).

### Visualisation Enhancements
- **3D model loading** — replace the simple box with an OBJ/STL model (drone, robot arm, human body) for more realistic visualisation.
- **Data recording & playback** — save sensor sessions to CSV/SQLite and replay them through the 3D view offline.
- **Web-based dashboard** — replace PyQt with a browser-based viewer (Three.js + WebSocket) so no Python installation is needed on the viewing end.
- **Multi-sensor view** — display multiple IMU nodes simultaneously for full-body or multi-joint tracking.
- **Quaternion display** — show quaternion values alongside Euler angles and visualise gimbal lock regions.

### Data & Analytics
- **CSV / SQLite data logging** — record timestamped sensor data for later analysis in Python, MATLAB, or Excel.
- **FFT / frequency analysis** — compute and display the frequency spectrum of vibration data in real time.
- **Step counting / gesture recognition** — use accelerometer patterns to detect steps, taps, or predefined gestures.
- **Machine learning integration** — feed sensor data into a TensorFlow Lite model on the ESP32 for on-device activity recognition.

### Platform & Deployment
- **Cross-platform packaging** — bundle the Python app into a standalone `.exe` (PyInstaller) or `.app` for users without Python.
- **Mobile companion app** — Flutter or React Native app receiving BLE data and rendering the 3D view on a phone.
- **ROS2 integration** — publish IMU data as `sensor_msgs/Imu` messages on a ROS2 topic for robotics development pipelines.

---

## Known Limitations

| Limitation | Explanation |
|------------|-------------|
| **Yaw drift** | Without a magnetometer, yaw is estimated by integrating gyroscope data, which accumulates error (~1-5°/min depending on sensor quality). Use an MPU9250 or external magnetometer for stable heading. |
| **No position tracking** | Double-integrating noisy accelerometer data results in unbounded position drift within seconds. Reliable position requires external references (GPS, UWB, visual odometry, motion capture). This visualiser shows **orientation only**. |
| **Vibration sensitivity** | The accelerometer-based angle reference is affected by external forces and vibration. The complementary filter mitigates this but doesn't eliminate it. |
| **Single-sensor only** | Currently only supports one MPU6050. Multi-sensor setups would require protocol and UI changes. |
| **USB tethered** | Data is streamed over USB-Serial. For wireless operation, Wi-Fi or BLE streaming would need to be implemented. |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| **`Serial port not found`** | Check the port in Device Manager → Ports (COM & LPT). Install the [CP2102 driver](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers) or [CH340 driver](http://www.wch-ic.com/downloads/CH341SER_EXE.html) if the port doesn't appear. |
| **`Access denied` on COM port** | Close Arduino Serial Monitor — only one program can use a COM port at a time. |
| **Garbled serial output** | Ensure baud rate is **115200** on both the ESP32 code and Serial Monitor. |
| **3D view doesn't rotate** | Verify the CSV lines have exactly 9 comma-separated numeric values. Check for initialization messages (`MPU6050 Initialized`) that aren't CSV. |
| **`ModuleNotFoundError`** | Run `pip install -r requirements.txt` inside your virtual environment. |
| **MPU6050 not detected** | Check wiring (VCC to 3.3V, SDA to GPIO 21, SCL to GPIO 22). Try an [I2C scanner sketch](https://playground.arduino.cc/Main/I2cScanner/) to verify the sensor responds at address `0x68`. |
| **Very noisy readings** | Ensure solid wire connections (breadboard contacts can be flaky). Enable the DLPF (already set to ~44 Hz in the firmware). Keep the sensor away from motors and magnets. |
| **Python app freezes** | This can happen if the serial buffer overflows. Ensure only one instance of the visualiser is running. Restart the app. |

---

## Contributing

Contributions are welcome! Here are some ways to help:

1. Fork this repository.
2. Create a feature branch: `git checkout -b feature/my-feature`.
3. Commit changes: `git commit -m "Add my feature"`.
4. Push to your branch: `git push origin feature/my-feature`.
5. Open a Pull Request.

Please keep code style consistent with existing files and test with actual hardware before submitting.

---

## License

This project is open-source and available under the [MIT License](LICENSE).
