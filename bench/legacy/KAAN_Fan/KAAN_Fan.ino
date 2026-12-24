// KAAN supervised 12 V fan bench only. Classic ESP32, INA219, 0.100 ohm R100.
// Values are uncalibrated. Default A0/A1 address. No actuator pins.
#include <Arduino.h>
#include <Wire.h>

static const uint8_t addr = 0x40;
static uint32_t tick, seq = 0;

static bool writeConfig() {
  Wire.beginTransmission(addr);
  Wire.write((uint8_t)0);
  Wire.write((uint8_t)0x39);
  Wire.write((uint8_t)0x9B); // 12-bit, +/-320 mV shunt, triggered shunt + bus
  return Wire.endTransmission() == 0;
}
static bool readReg(uint8_t reg, uint16_t &value) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, (size_t)2) != 2) return false;
  int hi = Wire.read();
  int lo = Wire.read();
  if (hi < 0 || lo < 0) return false;
  value = (uint16_t)((hi << 8) | lo);
  return true;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  Wire.setClock(100000);
  tick = millis();
}

void loop() {
  double volts = 0, amps = 0, watts = 0;
  bool ok = true;
  for (int j = 0; j < 10; ++j) {
    uint16_t bus = 0, shunt = 0;
    if (!writeConfig()) ok = false;
    delay(5);
    if (!readReg(2, bus) || !(bus & 2) || (bus & 1) || !readReg(1, shunt)) ok = false;
    const double v = (bus >> 3) * 0.004;
    const double a = (int16_t)shunt * 0.000010 / 0.100;
    // Measurement screening only. Fusing and protection must be external.
    if (v < 10.8 || v > 13.2 || a < -0.003 || a > 1.0) ok = false;
    volts += v; amps += a; watts += v * a;
    tick += 100;
    int32_t remaining = (int32_t)(tick - millis());
    if (remaining > 0) delay(remaining);
    else { ok = false; tick = millis(); }
  }
  if (ok) {
    Serial.printf("K,%lu,%lu,%.5f,%.6f,%.7f\n", (unsigned long)seq,
      (unsigned long)millis(), volts / 10, amps / 10, watts < 0 ? 0.0 : watts / 10);
  } else {
    Serial.println("ERROR: check supply, I2C, range or conversion");
  }
  ++seq;
}
