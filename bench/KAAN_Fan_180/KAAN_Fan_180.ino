// KAAN FAN1, classic ESP32-WROOM-32 + INA219, R100 only.
// Meter only. GPIO21 is SDA, GPIO22 is SCL. No fan control output.
// KAAN,seq,V,mA,W,samples. Each line covers ten fresh triggered conversions.
#include <Arduino.h>
#include <Wire.h>

// FAN1 only. 180 mA nameplate, R100. At 180 mA expect 18 mV.
// +/-80 mV range, 12-bit bus, 32 shunt samples, single triggered pair.
// Preserve signed current. No tare, sign correction or learned offset.
static const uint16_t configWord = 0x29EB;
static const uint8_t addr = 0x40;
static uint32_t tick, seq = 0;
static bool trigger() {
  Wire.beginTransmission(addr);
  Wire.write((uint8_t)0);
  Wire.write((uint8_t)(configWord >> 8));
  Wire.write((uint8_t)configWord);
  return Wire.endTransmission() == 0;
}
static bool readReg(uint8_t reg, uint16_t &value) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, (size_t)2) != 2) return false;
  int hi = Wire.read(), lo = Wire.read();
  if (hi < 0 || lo < 0) return false;
  value = (uint16_t)((hi << 8) | lo);
  return true;
}
void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  Wire.setClock(100000);
  Serial.println("KAAN,READY,FAN1,29EB");
  tick = millis();
}
void loop() {
  double volts = 0, milliamps = 0, watts = 0;
  const char *err = nullptr;
  for (int j=0; j<10; ++j) {
    uint16_t bus=0, shunt=0, cfg=0;
    bool ok=trigger();
    delay(30);
    if (!ok || !readReg(2,bus) || !readReg(1,shunt) || !readReg(0,cfg)) err="NO_SENSOR";
    else if (cfg!=configWord || !(bus&2) || (bus&1)) err="CONVERSION";
    else {
      double v = (bus>>3)*0.004;
      double mA = (int16_t)shunt * 0.1; // 10 uV per count / 0.100 ohm, in mA
      // Reject near the ADC rail (75 mV) even if the math overflow flag is clear.
      if (mA < -5.0 || mA >= 750.0 || v>13.2) err="RANGE_OR_POLARITY";
      volts += v;
      milliamps += mA;
      watts += v*mA*0.001;
    }
    tick+=100;
    int32_t remaining=(int32_t)(tick-millis());
    if(remaining>0) delay(remaining);
    else {err="TIMING";tick=millis();}
  }
  // A disconnected 12 V source is visible during USB-only inspection.
  // The laptop rejects low voltage during powered tests.
  if(err) Serial.printf("KAAN,ERR,%s\n",err);
  else Serial.printf("KAAN,%lu,%.4f,%.3f,%.7f,10\n",(unsigned long)seq,
                      volts/10,milliamps/10,watts/10);
  ++seq;
}
