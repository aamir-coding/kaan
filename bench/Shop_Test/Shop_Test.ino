#include <Wire.h>
#include <Adafruit_INA219.h>
Adafruit_INA219 ina219;          // address 0x40
void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);            // SDA, SCL
  if (!ina219.begin()) {
    Serial.println("INA219 NOT FOUND");
    while (true) delay(100);
  }
  Serial.println("INA219 found");
}
void loop() {
  float volts = ina219.getBusVoltage_V();
  float mA    = ina219.getCurrent_mA();
  Serial.printf("%.2f V   %.1f mA   %.2f W\n",
                volts, mA, volts * mA / 1000.0);
  delay(500);
}
