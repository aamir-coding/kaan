# FAN1 · Demo recording and team narration

The silent 3 min 30 s video shows a bench photograph, three time-compressed dashboard recordings and a summary. Each minute of dashboard footage covers 16 minutes of live USB readings, with one captured view per completed second. The rocker was operated physically. The video shows the meter response, without camera footage of the operator. Use a team member's voice for the final cut. The clips can also be used in a broader software and hardware pitch.

## Suggested voiceover

### 00:00–00:12 · The question

If a technician says a motor was switched off during lunch, what should the owner count as energy saved? We tested that question with a real fan and three recorded breaks.

### 00:12–01:12 · Leave the load running

This fan stands in for one machine. An INA219 sensor measures the fan branch. An ESP32 sends ten-conversion averages to our offline gateway once a second. The switch is manual. KAAN has no control output.

For this first break we leave the fan running. Watch the alert open at three minutes on the station clock. We take no action. The energy counter keeps rising.

The first fifteen minutes are the break. The final minute lets the gateway close its record. The load used about 0.487 watt-hours, and the ledger credited zero. We now have a measured comparison run.

### 01:12–02:12 · Acknowledge and stop

Here the alert opens again. At minute four, our operator authorized an automated click on Done. At minute five, the operator switched the physical fan off.

The current fell from around 170 milliamps to about a tenth of a milliamp. The voltage remained near 11.7 volts. This lets us distinguish a stopped load from a disconnected supply.

The break used about 0.162 watt-hours. Using the preceding draw and observed stop interval, KAAN estimated 0.324 watt-hours avoided. It recorded one ledger entry. We retained the acknowledgement, original readings and decision for replay.

### 02:12–03:12 · Stop without acknowledgement

In the last trial we make almost the same physical change. This time nobody clicks Done.

Watch the watts fall again around minute five. This break used about 0.164 watt-hours, close to the previous run. Both stops reduced consumption, but only one linked a recorded action to the power drop.

Without an acknowledgement, KAAN leaves the ledger empty. This makes the distinction between a meter observation and a credited intervention visible to the owner. We replayed all three runs and reproduced all three decisions.

### 03:12–03:30 · Scope

The two runs differed by about 0.324 watt-hours. The estimate uses the same sensor, so independent calibration is still needed. Startup dips are logged separately. Our next step is to check the supply and validate the method on an industrial load.

## Claims for the submission

**Measured on FAN1.** Three 16-minute physical USB trials produced 2,880 one-second packets. During the 15-minute break, the left-running load consumed 0.48667 Wh. The acknowledged stop consumed 0.16238 Wh. The difference was 0.32429 Wh. The gateway estimated 0.32373 Wh avoided. A comparable stop without acknowledgement consumed 0.16391 Wh and earned zero ledger credit.

**Limits.** One uncalibrated DC load and one run per condition. The operator authorized an automated browser acknowledgement and manually moved the rocker. The setup recorded voltage dips before each steady trial. No factory savings, field accuracy, finance eligibility or safety certification follows from the bench. Keep the factory twin and synthetic bearing results labelled as simulations. Retain the startup record in the evidence.

**Evidence.** Run `python bench/report_session.py` with the three directories listed in the [evening report](../hardware/sessions/2026-12-29-evening/README.md). The raw source folders are left, both and stop. The original interface screenshots and videos are held locally.
