// KAAN FAN1 diagnostic v2. USB inspection only, no actuator pins.
// Classic ESP32, Wire SDA=21, SCL=22, INA219 at 0x40, R100.
// Do not feed these diagnostic frames into a live savings trial.
#include <Arduino.h>
#include <Wire.h>

static const uint8_t ADDRESS=0x40;
static uint16_t CONFIG;
static uint32_t nextTick, seq;
static bool wireReady;

static int trigger() {
  Wire.beginTransmission(ADDRESS);
  Wire.write((uint8_t)0);
  Wire.write((uint8_t)(CONFIG>>8));
  Wire.write((uint8_t)CONFIG);
  return Wire.endTransmission();
}
static int readReg(uint8_t reg, int &word) {
  Wire.beginTransmission(ADDRESS);
  Wire.write(reg);
  int rc=Wire.endTransmission(false);
  if(rc) return rc;
  if(Wire.requestFrom(ADDRESS,(size_t)2)!=2) return 100;
  int hi=Wire.read(), lo=Wire.read();
  if(hi<0 || lo<0) return 101;
  word=(hi<<8)|lo;
  return 0;
}
static uint16_t crc16(const char* s) {
  uint16_t r=0xffff;
  while (*s) {
    r^=(uint16_t)(uint8_t)*s++<<8;
    for(int j=0;j<8;j++) r=(r&0x8000)?(uint16_t)((r<<1)^0x1021):(uint16_t)(r<<1);
  }
  return r;
}
static unsigned flags(int bus,int shunt,int cfg) {
  unsigned bits=0;
  if(bus>=0 && shunt>=0) {
    double v=(bus>>3)*0.004;
    double ma=(int16_t)shunt*0.1;
    // Preserve the exact comparisons and conversion gates of the demo.
    if(!(bus&2)) bits|=8;
    if(bus&1) bits|=16;
    if(!(bits & 24)) {
      if(ma < -5.0) bits|=1;
      if(ma > 1000.0) bits|=2;
      if(v > 13.2) bits|=4;
    }
  }
  if(cfg>=0 && cfg!=CONFIG) bits|=32;
  return bits;
}
void setup() {
  Serial.begin(115200);
  wireReady=Wire.begin(21,22);
  if(wireReady) { Wire.setClock(100000); Wire.setTimeOut(20); }

  nextTick=millis();
}
void loop() {
  uint32_t start=millis();
  // Cycle 40, 80, 160, 320 mV ranges. Then repeat with 32 shunt samples.
  CONFIG=(seq & 4 ? 0x21EB : 0x219B) | ((seq & 3) << 11);
  int bus=-1,shunt=-1,cfg=-1,stage=0,rc=0;
  if(!wireReady) {stage=1;rc=102;}
  else {
    rc=trigger();
    delay(seq & 4 ? 30 : 5);
    if(rc) stage=2;
    else if((rc=readReg(2,bus))) stage=3;
    else if((rc=readReg(1,shunt))) stage=4;
    else if((rc=readReg(0,cfg))) stage=5;
  }
  unsigned bits=flags(bus,shunt,cfg);
  nextTick+=100;
  if((int32_t)(nextTick-millis())<=0) { bits|=64; nextTick=millis()+100; }
  // KD2,seq,uptime_ms,failed_step,i2c_status,config,bus,shunt,mask*CRC16
  // -1 means unavailable. Raw shunt is a 16-bit word in two's complement.
  char line[128];
  snprintf(line,sizeof(line),"KD2,%lu,%lu,%d,%d,%d,%d,%d,%u",
           (unsigned long)seq++,(unsigned long)start,stage,rc,cfg,bus,shunt,bits);
  Serial.printf("%s*%04X\n",line,(unsigned int)crc16(line));
  int32_t remaining=(int32_t)(nextTick-millis());
  if(remaining>0) delay(remaining);
}
