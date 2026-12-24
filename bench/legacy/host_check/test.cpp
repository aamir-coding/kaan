#include "../KAAN_Fan/KAAN_Fan.ino"
int main(){
  setup();
  loop();
  Wire.current=0; loop();
  Wire.bus=2;loop();
  Wire.bus=24000;loop();
  Wire.bus=24003;loop();
  Wire.bus=24002;Wire.current=65536-2000;loop();
  Wire.current=2000;Wire.missing=true;loop();
  assert(millis()==7000);
}
