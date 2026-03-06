"""
Real-time 3D visualisation of MPU6050 orientation streamed from ESP32 over serial.

Usage:
    python visualise_imu.py --port COM5          (Windows)
    python visualise_imu.py --port /dev/ttyUSB0  (Linux)
"""

import sys
import argparse
import serial
import numpy as np
from collections import deque

import pyqtgraph as pg
import pyqtgraph.opengl as gl
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget, QLabel


# ──────────────────── helpers ────────────────────

def euler_to_rotation_matrix(roll_deg, pitch_deg, yaw_deg):
    """Convert Euler angles (degrees) to a 4x4 rotation matrix."""
    r = np.radians(roll_deg)
    p = np.radians(pitch_deg)
    y = np.radians(yaw_deg)

    cr, sr = np.cos(r), np.sin(r)
    cp, sp = np.cos(p), np.sin(p)
    cy, sy = np.cos(y), np.sin(y)

    # Rotation matrix (ZYX convention)
    rot = np.array([
        [cy*cp,  cy*sp*sr - sy*cr,  cy*sp*cr + sy*sr],
        [sy*cp,  sy*sp*sr + cy*cr,  sy*sp*cr - cy*sr],
        [  -sp,           cp*sr,           cp*cr     ],
    ])

    m = np.eye(4)
    m[:3, :3] = rot
    return m


def build_box_mesh(sx=2.0, sy=1.0, sz=0.3):
    """Return vertices and faces+colours for a flat board (PCB-like shape)."""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    verts = np.array([
        [-hx, -hy, -hz], [ hx, -hy, -hz], [ hx,  hy, -hz], [-hx,  hy, -hz],  # bottom
        [-hx, -hy,  hz], [ hx, -hy,  hz], [ hx,  hy,  hz], [-hx,  hy,  hz],  # top
    ])
    faces = np.array([
        [0,1,2],[0,2,3],  # bottom
        [4,5,6],[4,6,7],  # top
        [0,1,5],[0,5,4],  # front
        [2,3,7],[2,7,6],  # back
        [0,3,7],[0,7,4],  # left
        [1,2,6],[1,6,5],  # right
    ])
    colours = np.zeros((len(faces), 4))
    # Top face — green
    colours[2:4] = [0.2, 0.7, 0.2, 1.0]
    # Bottom face — dark green
    colours[0:2] = [0.1, 0.4, 0.1, 1.0]
    # Sides — grey
    colours[4:] = [0.4, 0.4, 0.4, 1.0]
    return verts, faces, colours


# ──────────────────── main window ────────────────────

class IMUVisualiser(QWidget):
    HISTORY = 200  # number of data points for line graphs

    def __init__(self, port, baudrate):
        super().__init__()
        self.setWindowTitle("MPU6050 Real-Time Visualiser")
        self.resize(1400, 700)

        # Serial setup
        self._port = port
        self._baudrate = baudrate
        self.ser = serial.Serial(port, baudrate, timeout=0.05)

        # Data buffers
        self.roll = self.pitch = self.yaw = 0.0
        self.accel = [0.0, 0.0, 0.0]
        self.gyro  = [0.0, 0.0, 0.0]
        self.hist_roll  = deque([0]*self.HISTORY, maxlen=self.HISTORY)
        self.hist_pitch = deque([0]*self.HISTORY, maxlen=self.HISTORY)
        self.hist_yaw   = deque([0]*self.HISTORY, maxlen=self.HISTORY)
        self.hist_ax = deque([0]*self.HISTORY, maxlen=self.HISTORY)
        self.hist_ay = deque([0]*self.HISTORY, maxlen=self.HISTORY)
        self.hist_az = deque([0]*self.HISTORY, maxlen=self.HISTORY)

        # ── Layout ──
        main_layout = QHBoxLayout(self)

        # Left: 3D view
        self.gl_widget = gl.GLViewWidget()
        self.gl_widget.setCameraPosition(distance=6, elevation=25, azimuth=45)
        self.gl_widget.setMinimumWidth(500)

        # Grid
        grid = gl.GLGridItem()
        grid.setSize(10, 10)
        grid.setSpacing(1, 1)
        self.gl_widget.addItem(grid)

        # Axes indicator
        ax_x = gl.GLLinePlotItem(pos=np.array([[0,0,0],[2,0,0]]), color=(1,0,0,1), width=2)
        ax_y = gl.GLLinePlotItem(pos=np.array([[0,0,0],[0,2,0]]), color=(0,1,0,1), width=2)
        ax_z = gl.GLLinePlotItem(pos=np.array([[0,0,0],[0,0,2]]), color=(0,0,1,1), width=2)
        for a in (ax_x, ax_y, ax_z):
            self.gl_widget.addItem(a)

        # 3D Mesh (board)
        verts, faces, colours = build_box_mesh()
        self.mesh = gl.GLMeshItem(vertexes=verts, faces=faces, faceColors=colours,
                                  smooth=False, drawEdges=True, edgeColor=(0,0,0,1))
        self.gl_widget.addItem(self.mesh)

        main_layout.addWidget(self.gl_widget, stretch=2)

        # Right: 2D plots + labels
        right_layout = QVBoxLayout()

        # Numeric readout
        self.label = QLabel("Waiting for data...")
        self.label.setStyleSheet("font-family: Consolas; font-size: 13px;")
        right_layout.addWidget(self.label)

        # Orientation plot
        self.pw_orient = pg.PlotWidget(title="Orientation (deg)")
        self.pw_orient.addLegend()
        self.pw_orient.setYRange(-180, 180)
        self.curve_roll  = self.pw_orient.plot(pen='r', name='Roll')
        self.curve_pitch = self.pw_orient.plot(pen='g', name='Pitch')
        self.curve_yaw   = self.pw_orient.plot(pen='b', name='Yaw')
        right_layout.addWidget(self.pw_orient)

        # Accel plot
        self.pw_accel = pg.PlotWidget(title="Acceleration (g)")
        self.pw_accel.addLegend()
        self.pw_accel.setYRange(-2, 2)
        self.curve_ax = self.pw_accel.plot(pen='r', name='Ax')
        self.curve_ay = self.pw_accel.plot(pen='g', name='Ay')
        self.curve_az = self.pw_accel.plot(pen='b', name='Az')
        right_layout.addWidget(self.pw_accel)

        main_layout.addLayout(right_layout, stretch=3)
        self.setLayout(main_layout)

        # Timer for reading serial + updating visuals
        self.timer = QTimer()
        self.timer.timeout.connect(self.update)
        self.timer.start(20)  # 50 Hz

    # ── serial read ──
    def _try_reconnect(self):
        """Attempt to close and reopen the serial port after an error."""
        try:
            self.ser.close()
        except Exception:
            pass
        try:
            self.ser = serial.Serial(self._port, self._baudrate, timeout=0.05)
            self.label.setText(f"Reconnected to {self._port}. Waiting for data...")
        except serial.SerialException:
            self.label.setText(f"Port {self._port} unavailable — check connection and close Serial Monitor.")

    def read_serial(self):
        """Read all available lines, keep the latest valid one."""
        latest = None
        try:
            while self.ser.in_waiting:
                try:
                    line = self.ser.readline().decode('ascii', errors='ignore').strip()
                    if line.count(',') == 8:
                        latest = line
                except Exception:
                    pass
        except serial.SerialException as e:
            self.label.setText(
                f"Serial error: {e}\n"
                "Close Arduino Serial Monitor if open, then reconnecting..."
            )
            self._try_reconnect()
            return False
        if latest is None:
            return False
        try:
            parts = latest.split(',')
            vals = [float(v) for v in parts]
            self.roll, self.pitch, self.yaw = vals[0], vals[1], vals[2]
            self.accel = vals[3:6]
            self.gyro  = vals[6:9]
            return True
        except (ValueError, IndexError):
            return False

    # ── update visuals ──
    def update(self):
        if not self.read_serial():
            return

        # 3D rotation
        rot = euler_to_rotation_matrix(self.roll, self.pitch, self.yaw)
        tr = pg.Transform3D(rot.tolist())
        self.mesh.setTransform(tr)

        # History
        self.hist_roll.append(self.roll)
        self.hist_pitch.append(self.pitch)
        self.hist_yaw.append(self.yaw)
        self.hist_ax.append(self.accel[0])
        self.hist_ay.append(self.accel[1])
        self.hist_az.append(self.accel[2])

        # 2D curves
        self.curve_roll.setData(self.hist_roll)
        self.curve_pitch.setData(self.hist_pitch)
        self.curve_yaw.setData(self.hist_yaw)
        self.curve_ax.setData(self.hist_ax)
        self.curve_ay.setData(self.hist_ay)
        self.curve_az.setData(self.hist_az)

        # Label
        self.label.setText(
            f"Roll  {self.roll:+7.1f}°    Pitch {self.pitch:+7.1f}°    Yaw {self.yaw:+7.1f}°\n"
            f"Ax {self.accel[0]:+6.3f}g   Ay {self.accel[1]:+6.3f}g   Az {self.accel[2]:+6.3f}g\n"
            f"Gx {self.gyro[0]:+7.1f}°/s  Gy {self.gyro[1]:+7.1f}°/s  Gz {self.gyro[2]:+7.1f}°/s"
        )

    def closeEvent(self, event):
        self.ser.close()
        event.accept()


# ──────────────────── entry point ────────────────────

def main():
    parser = argparse.ArgumentParser(description="MPU6050 IMU real-time visualiser")
    parser.add_argument("--port", required=True, help="Serial port (e.g. COM5, /dev/ttyUSB0)")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default 115200)")
    args = parser.parse_args()

    app = QApplication(sys.argv)
    win = IMUVisualiser(args.port, args.baud)
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()