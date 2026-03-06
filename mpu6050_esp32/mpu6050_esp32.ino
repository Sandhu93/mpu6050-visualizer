/*
  MPU6050 + ESP32 — Sends accelerometer & gyroscope data over Serial
  Wiring:
    MPU6050 VCC  → ESP32 3.3V
    MPU6050 GND  → ESP32 GND
    MPU6050 SDA  → ESP32 GPIO 21
    MPU6050 SCL  → ESP32 GPIO 22
*/

#include <Wire.h>

// MPU6050 I2C address
const uint8_t MPU6050_ADDR = 0x68;

// Raw sensor values
int16_t ax_raw, ay_raw, az_raw;
int16_t gx_raw, gy_raw, gz_raw;

// Scaled values
float ax, ay, az;   // g
float gx, gy, gz;   // deg/s

// Complementary filter angles
float roll  = 0.0;
float pitch = 0.0;
float yaw   = 0.0;

unsigned long prevTime = 0;

void writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(reg);
  Wire.write(value);
  Wire.endTransmission(true);
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);   // SDA=21, SCL=22 (ESP32 defaults)
  Wire.setClock(400000); // 400 kHz I2C

  // Wake up MPU6050 (clear sleep bit)
  writeRegister(0x6B, 0x00);
  delay(100);

  // Configure accelerometer: ±2g (sensitivity 16384 LSB/g)
  writeRegister(0x1C, 0x00);

  // Configure gyroscope: ±250°/s (sensitivity 131 LSB/°/s)
  writeRegister(0x1B, 0x00);

  // Digital low-pass filter: ~44 Hz bandwidth
  writeRegister(0x1A, 0x03);

  prevTime = millis();
  Serial.println("MPU6050 Initialized");
}

void readMPU6050() {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(0x3B);  // Start of accel data registers
  Wire.endTransmission(false);
  Wire.requestFrom(MPU6050_ADDR, (uint8_t)14, (uint8_t)true);

  ax_raw = (Wire.read() << 8) | Wire.read();
  ay_raw = (Wire.read() << 8) | Wire.read();
  az_raw = (Wire.read() << 8) | Wire.read();
  Wire.read(); Wire.read(); // skip temperature
  gx_raw = (Wire.read() << 8) | Wire.read();
  gy_raw = (Wire.read() << 8) | Wire.read();
  gz_raw = (Wire.read() << 8) | Wire.read();

  // Convert to physical units
  ax = ax_raw / 16384.0;  // g
  ay = ay_raw / 16384.0;
  az = az_raw / 16384.0;
  gx = gx_raw / 131.0;   // deg/s
  gy = gy_raw / 131.0;
  gz = gz_raw / 131.0;
}

void computeAngles(float dt) {
  // Accelerometer-based angles
  float accelRoll  = atan2(ay, az) * 180.0 / PI;
  float accelPitch = atan2(-ax, sqrt(ay * ay + az * az)) * 180.0 / PI;

  // Complementary filter (gyro 96% + accel 4%)
  roll  = 0.96 * (roll  + gx * dt) + 0.04 * accelRoll;
  pitch = 0.96 * (pitch + gy * dt) + 0.04 * accelPitch;
  yaw  += gz * dt;  // No magnetometer correction — will drift over time
}

void loop() {
  unsigned long now = millis();
  float dt = (now - prevTime) / 1000.0;
  prevTime = now;

  readMPU6050();
  computeAngles(dt);

  // Send CSV: roll, pitch, yaw, ax, ay, az, gx, gy, gz
  Serial.print(roll,  2); Serial.print(',');
  Serial.print(pitch, 2); Serial.print(',');
  Serial.print(yaw,   2); Serial.print(',');
  Serial.print(ax, 4);    Serial.print(',');
  Serial.print(ay, 4);    Serial.print(',');
  Serial.print(az, 4);    Serial.print(',');
  Serial.print(gx, 2);    Serial.print(',');
  Serial.print(gy, 2);    Serial.print(',');
  Serial.println(gz, 2);

  delay(20);  // ~50 Hz update rate
}
