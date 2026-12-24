These checks used software, mock signals and a simulated serial device.
No board was connected or programmed. These are developer test results,
never evidence from the physical fan. Use python bench/test_station.py for the local test.
Firmware compilation output is in compile.txt. The mock USB test covered
the browser inspection, meter comparison, D key, 960 samples and save.
The browser rehearsal and replay used a 120 mA synthetic signal at 12 V.
The browser log shows break energy first and estimated saving second.
