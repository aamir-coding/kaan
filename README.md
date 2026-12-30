# KAAN · Kilowatt-Aware Asset Network

**Schneider Electric Yuva Yodha 2026 · Smart Manufacturing · Phase 2 · Hardware Prototype**

**A fan stopped twice. KAAN credited one stop.** In [three recorded FAN1 trials](hardware/sessions/2026-12-29-evening/README.md), the acknowledged stop used 0.32429 Wh less than the left-running control. The gateway estimated 0.32373 Wh. A second stop without acknowledgement earned zero credit. The operator switched the fan by hand and authorised software to click Done. One uncalibrated sensor recorded all 2,880 packets.

A monthly electricity bill cannot tell a supervisor which motor ran through lunch. KAAN attaches a cost to that missed stop, tells the technician what to check and records how much off time the meter actually observed. The gateway runs locally. People decide what to switch.

[Guided tour](docs/GATEWAY.md#guided-tour) · [Try the factory](#run-the-factory) · [Run the fan station](bench/README.md) · [Inspect the results](docs/FACTORY_RESULTS.md) · [Trace the changes](docs/HISTORY.md) · [Phase 2 checklist](submission/README.md)

![The simulated factory and the fan station use the same gateway logic with separate records](submission/KAAN_architecture.png)

## Software and bench evidence

| Component | Evidence as of 30 December 2026 |
|---|---|
| Offline gateway | A 15-motor plant twin, 176.5 kW connected, feeds the actual gateway. SQLite storage, local browser views, a savings ledger and read-only industrial interfaces. [Operating guide](docs/GATEWAY.md) |
| Energy and maintenance | Health screening starts on day one. In the simulated factory, break, shift, overnight, leak, peak and excess-load alerts start after a 14-day baseline. The isolated FAN1 site uses a scheduled break with learning disabled. [Verification](docs/SOFTWARE_VERIFICATION.md) |
| FAN1 | The ESP32 and INA219 recorded three 16-minute trials. Raw traces and gateway replays are [available here](hardware/sessions/2026-12-29-evening/README.md). Startup dips remain unresolved. Reference calibration and formal ten-cycle endurance are pending. [Circuit and bill of materials](hardware/README.md) |
| Industrial nodes | Health, panel and receiver sketches have host syntax checks. The C signal processing has a Python comparison. Target builds, calibration, field deployment and EcoStruxure interoperability remain open. [Hardware review](docs/HARDWARE_REVIEW.md) |

### A one-minute restart matters

Suppose a 6 kW motor stops at 08:06 and restarts at 08:07 during a break ending at 08:15. Crediting the whole remaining break would book 0.90 kWh. The observed minute supports **0.10 kWh** at the previous draw. KAAN requires a named acknowledgement, waits for the measured stop interval and caps it at restart, missing evidence or the scheduled limit. A stop without an acknowledgement and an acknowledgement without a stop both earn zero. [Regression tests](tests/test_ledger_timing.py)

Repair claims use different evidence. The gateway compares operating conditions and can withhold credit when noise or load changes conceal the repair. A hash-linked export can be checked against a separately retained report. The hash cannot establish physical accuracy or operator identity.

## Run the factory

Use Python 3.13 and a clean virtual environment. The first install needs access to the dependencies. Run from the repository root on a trusted local network. The demonstration server can listen on network interfaces and has shared simulator controls. Keep real customer data and credentials out of this demo.

```sh
git clone https://github.com/aamir-coding/kaan.git
cd kaan
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. Then run the following.

```sh
python -m pip install -r requirements.txt -r bench/requirements.txt
python run_demo.py
```

For a judge walkthrough, open [Guided tour](http://localhost:8000/#/tour) after starting the server.
Use the checkboxes and off-time slider to test the credit rule, then compare the three physical recordings.
The tour reads the saved results without sending commands. Pick Hindi or Tamil from the profile menu.

1. Open [localhost:8000](http://localhost:8000) for the plant overview. To choose a role, use the profile menu and **Switch workspace**. In **Motors**, inspect blower B1's initial health warning.
2. Open **Simulation** and jump to day 15. The first two weeks supply the baseline. Check **Overview** for the owner's itemised waste and **Alerts** for grouped actions.
3. Follow the simulated staff or acknowledge an open stop alert. Watch for meter confirmation. Inspect the resulting ledger row and retain the matching report with its CSV.
4. Open [Fan trials](http://localhost:8000/#/fan1). Compare all three recorded physical trials on the same time axis. Select **Break energy** and **15:00** to compare consumption. **Export readings** downloads the original one-second power series. No USB connection is required.
5. Stop the server with Ctrl+C. To try FAN1 separately, run `python bench/app.py` and use **Rehearse**. A 120 mA simulated fan gives a 48-second practice run. [Live procedure and safeguards](bench/README.md)

### Earlier technician views

The [earlier gallery](submission/screenshots/) shows the same synthetic factory in English, Hindi and Tamil. The third screen opens a repair card. Use the guided tour above for the current interface and physical trial comparison.

<p align="center">
  <img src="submission/screenshots/05_phone_alert_english.png" width="28%" alt="English technician alert">
  <img src="submission/screenshots/06_phone_alert_hindi.png" width="28%" alt="Hindi technician alert">
  <img src="submission/screenshots/07_phone_alert_tamil_with_fix_card.png" width="28%" alt="Tamil action card">
</p>

## Results and limitations

**Simulation B** compares nine cohorts of 40 factory seeds. Each has a 14-day baseline and 28 days of evaluation. Each seed runs with two switch-off probabilities plus a no-action control. The intervention cases also include repairs. Throughput stays constant by construction.

| Scenario | Median reduction in energy per unit | Ledger P90 error | Before/after P90 error | Above +1% |
|---|---:|---:|---:|---:|
| 40% switch-off probability, 360 cases | 3.22% | 3.53% | 218.79% | 9 |
| 75% switch-off probability, 360 cases | 6.01% | 2.68% | 112.80% | 4 |

Across **720 interventions**, the 90th percentile of absolute error relative to true simulated saving was **3.06%**. The same measure for a before/after energy-per-unit comparison was **172.14%**. Median signed error was −1.27%. Of 88 overestimates, 13 exceeded +1%. All 360 no-action controls recorded zero credit. [Per-cohort breakdown and definitions](docs/FACTORY_RESULTS.md)

**Simulation A** used 1,600 synthetic bearing captures. At 0.03 g, the single-feature study counted 88/100 detections, the shipped packet rule counted 72/100 hits, and the three-hit gateway triggered in 11/33 groups. At 0.05 g it triggered in 33/33 groups. The healthy recordings also informed calibration. No field sensitivity or monthly false-alarm rate follows from these counts. [Full study](sims/results/sim_a.txt)

**Small repairs** remain the main uncertainty. Stricter timing checks withheld 11 previously paid zero-effect orders and also withheld 221 genuine short-history payments. Longer histories helped in some conditions. A second electrical meter can share the original load disturbance. [Persistence study](docs/PERSISTENT_NOISE_AUDIT.md) · [Independent reference study](docs/REFERENCE_INVESTIGATION.md)

### Costs and pilot assumptions

The team reports **₹1,500** spent on FAN1, including ₹200 for eight spacers. The industrial design has a different scope. A 15-motor installation is estimated at ₹77,700–1,35,800 to deliver before ongoing support. The illustrative selling price is ₹80,000–1,40,000 plus ₹300 per motor each month. These estimates need quotations and a pilot. [Scenario calculations](sims/results/impact.txt)

## Verify from a clone

The [30 December validation](docs/RELEASE_CHECK.md) covers 268 automated tests, the physical session replay and checks on saved simulation outputs. To reproduce the checks, run the following in a disposable checkout. The release tool rebuilds an ignored archive of the earlier gallery.

```sh
python tools/verify_release.py --reference
python bench/report_session.py hardware/sessions/2026-12-29-evening/left hardware/sessions/2026-12-29-evening/both hardware/sessions/2026-12-29-evening/stop
```

Install GCC and G++ for both host firmware checks. The release total includes the [earlier logger](bench/legacy/README.md) and its ten tests. The [reproduction guide](docs/SOFTWARE_VERIFICATION.md#reproduce-and-inspect) covers simulations that write files. The [pre-bench record](docs/VALIDATION.md) preserves the earlier checks.

## Source map

| Directory | Contents |
|---|---|
| [kaan](kaan/) · [web](web/) · [config](config/) | Gateway, twin, dashboard and synthetic site configuration |
| [sims](sims/) · [tests](tests/) · [tools](tools/) | Experiments, raw results, regression tests, export and reference verification |
| [firmware](firmware/) | Industrial node sources and host checks |
| [bench](bench/) · [hardware](hardware/) | FAN1 station, ESP32 build, acceptance sheet and trial procedure |
| [docs](docs/) · [submission](submission/) | Audit chronology, decisions, study reports, architecture and presentation material |

The pre-bench build is preserved in Git. Keep USB diagnostic data separate from powered acceptance and the three live trials. See [project provenance](PROVENANCE.md).
