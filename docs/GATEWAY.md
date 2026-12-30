# Gateway and plant twin · operating guide

KAAN (Kilowatt-Aware Asset Network) monitors motor electricity and screens for
maintenance issues offline. The plant twin and vibration studies use synthetic
inputs. The [Fan trials view](../hardware/sessions/2026-12-29-evening/README.md) replays recorded
measurements from a separate physical DC fan. See [verification notes](SOFTWARE_VERIFICATION.md) for the
Phase 2 fixes, measured software results, assumptions and remaining limitations.
See the [persistent noise audit](PERSISTENT_NOISE_AUDIT.md) for the gateway timing checks and missed small repairs.
The [reference meter investigation](REFERENCE_INVESTIGATION.md) includes a read-only controlled-run reviewer, simulated results and a bench recording template.

**What runs today, on a laptop, with no hardware**

- the **site gateway** software: rules, per-motor anomaly score, the savings ledger, the phone
  dashboard, a read-only Modbus TCP server and an optional OPC UA server
- a **plant twin**: a simulated 15-motor factory (176.5 kW connected) that sends the gateway exactly
  what the real nodes will send, and stands in for the people who act on alerts
- **both simulations** from the deck, rebuilt and run through this code, plus the impact model and a
  battery-life projection
- the **health-node signal processing in C**, compiled on a PC and checked against the Python reference
- a **verification report** an auditor or lender can print, and a standalone script that re-checks
  the ledger without trusting the gateway

**What still needs an industrial test rig**

- the three firmware sketches in `firmware/` (health node, panel node, LoRa receiver) are written
  and parse cleanly against stand-in library headers, but have **not been built with the real
  libraries or flashed**
- the factory results require independent validation on industrial equipment. The physical FAN1 test covers the idle-stop rule only

## Run it

Run all commands from the repository root. See [installation](../README.md) and [the separate FAN1 station](../bench/README.md).

Use Python 3.13 with `numpy` and `scipy`. Install dependencies before going offline. The separate FAN1 station also uses `pyserial`.

```bash
python run_demo.py
```

The web app opens at [localhost:8000](http://localhost:8000). A new browser starts on Overview.
Select the profile icon and **Switch workspace** for the owner, supervisor, technician, installer or auditor.
The selected workspace determines the next starting page. Direct links still open the requested page.

The **Simulation** control at the top changes the shared factory twin. It is absent on a real gateway.
Select **Fan trials** to inspect recorded hardware separately.

### Guided tour

Start the gateway and open [English](http://localhost:8000/?lang=en#/tour),
[हिन्दी](http://localhost:8000/?lang=hi#/tour) or [தமிழ்](http://localhost:8000/?lang=ta#/tour).
The five steps work without an internet connection once the gateway is running.

1. **Waste.** One illustrative 6 kW motor runs through a 15-minute break. At ₹8/kWh that costs ₹12.
2. **Alert.** Follow three consecutive idle readings. The operator decides whether a stop is safe.
3. **Credit.** Turn off either confirmation. Credit falls to zero. Restore both, then move the slider from one to nine minutes to see 0.10 to 0.90 kWh. The example assumes constant demand and a stop at 08:06. The scheduled break ends at 08:15.
4. **Fan trials.** Compare measured energy with the amount credited for each run. Follow the link for the recorded traces and export.
5. **Evidence.** Inspect the absolute error and cases above 1% overestimation across the archived factory simulations. Zero-action controls are counted separately.

The worked example is local to the page. The tour sends no commands and never acknowledges an alert.
The linked workspaces are the normal application, where actions can affect the shared demonstration.
Use **Resume tour** to return to the same step. The last two steps draw on different sources and use different units.

### Walk through the simulated factory

1. **Day 1.** Open *Motors*. Dust-collector blower B1 already has an alert: vibration in zone C with
   most of it at twice running speed. The screening rule uses vibration bands and shaft harmonics.
2. Open **Simulation** and press **Go to day 15**. About 20 seconds later the two-week baseline is
   done. *Overview* now shows the itemised "bill": which motors ran with nothing to do, in rupees.
3. Set the speed to **1 h/s** and watch *Alerts*. Motors left on in a break raise an alert after three
   readings in a row. The simulated staff act on 75% of them (the slider). Press **Done, switched
   off** yourself on one. Wait until the observed off interval closes before looking for the credit.
4. **Day 16.** A small outer-race fault is seeded on cooling pump W1. Within about two hours KAAN
   raises "early bearing wear" while overall vibration is still in zone B.
5. **Day 18.** Shot blast G1 starts drawing 12% more. Three hours later KAAN says so, with the
   rupee cost per week.
6. Press **+1 week** a couple of times. *Savings ledger* shows one hash-chained row per verified
   saving and the leak repair and alignment fix measured before and after; *Reports* has the weekly report.
7. *Integrations* shows the live Modbus registers and OPC UA, *Upgrade leads* the motors worth a drive for a
   Schneider partner, and *Evidence* both simulations.

Switch the language (EN / हिं / த) from the avatar menu at any point: alerts and fix cards follow.
Press **Ctrl K** (or **/**) anywhere to search motors, alerts, pages and actions.

### Maintaining the languages

The original English text provides the keys for `web/app/page-languages.js` and `shell-languages.js`.
Dynamic messages preserve readings with numbered captures. Update both translations when changing
the English copy. The standalone tools use `web/tool-shell.js`, `web/tool-shell.css` and the `web/aux-*.js` catalogs. They share the page catalog where applicable.
The walkthrough, recorded comparison and station supply their own language strings.
Run `python tools/check_dashboard.py` and `python tools/check_repair_browser.py` with Playwright and
Chrome available. Review print previews for tables, identifiers and page breaks after changing report text.

### Compare the recorded fan trials

Open [Fan trials](http://localhost:8000/#/fan1) from Overview or Evidence. The chart aligns three separate
runs by elapsed second. Select **03:00** for the alert, **04:00** for the authorized software acknowledgement
in the second trial and **05:00** for the manual stop cue. The measured stops follow the cue. Switch to
**Break energy** and select **15:00**. Compare the running control with both stops. Only the acknowledged
stop earned a credit. The last minute of each recording closes the trial and stays outside the energy window.

The comparison is read-only. It never sends a command to the fan, writes to the factory ledger or combines
the factory simulation with physical readings. The result applies to one uncalibrated 12 V fan.
[Original records and limits](../hardware/sessions/2026-12-29-evening/README.md)

**Export readings** gives 960 elapsed seconds and three power columns in watts. To check the bundled values
against the original files and recompute the ledger, run `python tools/build_fan1_web.py --check` with the
bench requirements installed. To check the pooled factory results run `python tools/factory_report.py`.
The optional `python tools/check_dashboard.py` requires Playwright and installed Chrome. It runs a private
loopback fixture with a paused twin, grouped alerts and no serial connection.

### The web app

The dashboard uses a sidebar on a PC and a bottom bar on phones. Light and dark themes follow the device by
default. Select English, Hindi or Tamil in the profile menu. The gateway remembers the selection on
this browser. An explicit `?lang=en`, `?lang=hi` or `?lang=ta` takes precedence. Standalone screens and
print previews include language controls. The FAN1 station has a separate local preference.
Operator identities, hardware IDs, units, source recordings, protocol fields and machine-readable exports
retain their source values. The application uses gateway-served HTML, CSS and JavaScript with no CDN or web fonts.

| Group | Page | What it is for |
| --- | --- | --- |
| Operate | Overview | Plant power, waste, verified savings, payback, where the money leaked, today's actions |
| | Guided tour | Five read-only steps from a missed stop to the physical trials and archive |
| | Motors | Every motor as a card or a table, with filters and search; each motor has power, health, alert history and details |
| | Alerts | What is wrong, what it costs and what to do with your hands; **Done** credits the saving once the meter agrees |
| | Shop floor | The supervisor's view: what to do now, what is running idle, the lock-up check at closing time |
| Prove | Savings ledger | Search the latest 300 rows and the first 12 hash characters. Export the full chain as CSV |
| | Fan trials | Recorded power, cumulative break energy and CSV export |
| | Reports | The weekly report against the baseline, with a link to the printable verification report |
| | Upgrade leads | Motors worth a drive or a better motor, for a Schneider partner |
| Install and devices | Installation | The electrician's checks, switch test, swap and sign-off (below) |
| | Devices | Panel nodes, health nodes, signal, battery and the gateway clock |
| System | Text messages, Integrations, Evidence, Settings | The SMS outbox and contacts, Modbus and OPC UA, the simulations, and preferences |

Each workspace opens on its own home page: the owner on *Overview*, the shift supervisor on *Shop floor*, the
technician on *Alerts*, the installer on *Installation* and the auditor on *Savings ledger*.
The earlier dashboard remains available at http://localhost:8000/classic for comparison with the archived screenshot gallery.

### Pages for each person

Four more pages stand on their own, for one person each:

| Page | For | What it does |
| --- | --- | --- |
| http://localhost:8000/setup | The electrician installing the kit (also in the app as *Installation*) | One row per panel input with a lamp, the live readings and, when something is wrong, the fix: CT reversed, CT on the wrong phase, no voltage, voltage tapped phase to phase, CT too small or too big for the motor, more power than the nameplate. A **switch test** lists every input that turned on or off in the last 6 minutes, so switching one motor at the starter proves which input it is on; **Swap** fixes a crossed cable in software. Health nodes show signal strength and whether the node is loose. **Sign off** is refused while any fault is open. The demo strip seeds install mistakes to try it. |
| http://localhost:8000/commission | The installer's customer | The printable commissioning certificate, with a fingerprint of the signed-off wiring |
| http://localhost:8000/labels | The technician | An A4 sheet of motor labels to print and stick on each motor: ID, location, panel input, and a QR code that opens that motor's page on a phone. The first card has a QR code to join the gateway's Wi-Fi. |
| http://localhost:8000/floor | The shift supervisor | A wall screen in large type and three languages: what to do now, plant kW, today's waste and verified savings. It chimes (and can read out) new alerts. Around closing time it lists what is still running, or says it is safe to lock up. |

The owner's *Overview* has a payback card (spent against saved, and the month it pays off) and a button that
writes the week's result as a message to forward. Alerts and a daily summary can also go out as text messages;
see *Text messages* in the app, which shows the outbox.

Other entry points:

```bash
python -m unittest discover -s tests -v      # includes two compiler checks when gcc and g++ are on PATH
python -m sims.sim_a_bearing                 # simulation A, about 30 seconds
python -m sims.sim_b_factories               # seeds 1000-1039
python -m sims.sim_b_factories --seed-start 2000
python -m sims.sim_b_factories --seed-start 3000
python -m sims.sim_b_factories --seed-start 7000
python -m sims.sim_b_factories --seed-start 8000
python -m sims.sim_b_factories --seed-start 9000
python -m sims.sim_b_factories --seed-start 10000
python -m sims.calibrate_demo
python -m sims.check_alignment
python -m sims.check_alignment_window
python -m sims.check_repair_noise
python -m sims.check_repair_noise --holdout
python -m sims.check_screen_energy
python -m sims.trace_repair_noise
python -m sims.review_power_only
python -m sims.check_production_repairs
python -m sims.check_production_repairs --holdout
python -m sims.trace_production
python -m sims.check_uncertainty
python -m sims.check_uncertainty --holdout
python -m sims.measurement_diagnostics
python -m sims.check_uncertainty --fresh
python -m sims.trace_persistence
python -m sims.check_repair_history
python -m sims.extend_repairs
python -m sims.check_duration_sampling
python -m sims.trace_ineffective
python -m sims.sim_b_factories --seed-start 11000
python -m sims.sim_b_factories --seed-start 15000
python -m sims.trace_credit_cases
python -m sims.check_compressor_no_change
python -m sims.compare_release
python -m sims.analyse_stops
python -m sims.trace_recovery
python -m sims.check_outliers                # replay simulation cases above 10% absolute error
python -m sims.impact_model                  # the slide-10 arithmetic
python -m sims.battery_model                 # assumed currents and radio airtime
python tools/check_results.py
python firmware/host_test/run_host_test.py   # firmware DSP against the Python reference (needs gcc)
python firmware/host_test/check_sketches.py  # syntax-check the three sketches (needs g++)
python tools/verify_ledger.py ledger.csv     # internal consistency only without a saved head hash
python tools/modbus_read.py                  # read the running gateway like a SCADA would
python tools/capture_screenshots.py          # retake every screenshot in submission/screenshots (needs Chrome or Edge)
python run_demo.py --opcua                   # also serve OPC UA (needs: pip install asyncua)
python run_gateway.py --site config/site.example.json   # the gateway alone, waiting for real nodes
python run_gateway.py --site config/site.example.json --modem COM5   # ... and send alert texts through a GSM/4G modem (needs: pip install pyserial)
python -m kaan.twin --gateway http://localhost:8000   # the twin over HTTP, the real wire protocol
```

### Host the demo online

The `Dockerfile` runs the same demo on any container host. It serves on `$PORT`, opens on day 22 with simulated
savings visible, runs at one simulated minute per second, and exits after day 60 so the host restarts it fresh.

- **Render** (free): in the Render dashboard, *New > Blueprint*, pick this repo. `render.yaml` sets it up. The
  free plan sleeps after 15 idle minutes, and its small CPU share makes the first boot take a few minutes.
- **Fly.io**: `flyctl launch --copy-config --no-deploy`, then `flyctl deploy`. `fly.toml` sets it up.

Everyone who opens a hosted demo shares the one simulated factory, including its *Simulation* controls.

## What is in the folder

| Path | What it is |
| --- | --- |
| `kaan/dsp.py`, `kaan/bearing.py`, `kaan/packet.py` | Health-node feature extraction, bearing and ISO physics, the 45-byte LoRa packet |
| `kaan/signals.py` | Synthetic vibration and the two accelerometer models (IIS3DWB, MPU6050) |
| `kaan/site.py` | Site, motors, tariff and shift calendar |
| `kaan/gateway/engine.py` | The rules, the anomaly score and the crediting logic |
| `kaan/gateway/ledger.py`, `db.py` | The hash-chained M&V ledger and the SQLite store (the deck's data model) |
| `kaan/gateway/api.py`, `views.py`, `i18n.py` | Node ingest, dashboard API, alerts in three languages |
| `kaan/gateway/modbus.py`, `opcua_server.py` | Read-only Modbus TCP and OPC UA |
| `kaan/twin/` | The simulated factory, its habits and its staff |
| `web/app/` | The web app: `index.html` (the shell), `app.css` (design system), `core.js` (helpers, charts, dialogs), `pages.js` and `install.js` (the pages), `boot.js` (navigation, search, demo panel) |
| `web/index.html`, `app.js`, `style.css` | The first dashboard, now at `/classic` |
| `sims/` | Simulations A and B, impact model, battery model; results in `sims/results/` |
| `firmware/common/` | The C port of the feature extraction and the packet (tested on a PC) |
| `web/report.html` | The printable savings verification report |
| `config/site.example.json` | A site described as a file: motors, shifts, breaks, tariff |
| `firmware/health_node`, `panel_node`, `lora_receiver` | PlatformIO sketches, not yet built with the real libraries or flashed |
| `firmware/host_test/` | PC checks: the C port against Python, and a syntax check of the sketches against stub headers |
| `kaan/gateway/commission.py`, `kaan/twin/wiring.py` | Installer checks and sign-off; the twin's wiring, where install mistakes can be seeded |
| `kaan/gateway/labels.py`, `kaan/qr.py` | The motor label sheet and the QR encoder behind it (no library) |
| `kaan/gateway/notify.py`, `clock.py` | Alert text messages with rate limits; the gateway clock check |
| `web/setup.html`, `commission.html`, `floor.html` | Installer page, commissioning certificate, shop-floor wall screen |
| `docs/HARDWARE_REVIEW.md` | What the hardware must change before a real factory, with costs |
| `tests/`, `tools/` | Tests; ledger verifier; Modbus reader; LoRa serial bridge |

## How the gateway decides

**Energy, from one kW and power-factor reading per motor per minute**

| Rule | What it looks for | Credit when acted on |
| --- | --- | --- |
| Left on in a break | motor on while the shift calendar says break | metered draw x minutes to the end of the break |
| Left on after the shift | process motor on after the last shift | observed stop capped by comparable unassisted durations and, if supported, a commissioned median |
| Left on overnight | utility or compressor on with the plant shut | observed off minutes until morning at prior draw, with a capped combined reference for a confirmed repaired lead compressor |
| Air leaks | Power during low-demand breaks | On a calibrated lead/trim pair, compare break draw and estimate avoided trim load minute by minute. Otherwise use the aggregate comparison. |
| Evening peak | a flexible load running 18:00 to 22:00 | kWh moved x the peak surcharge (rupees only) |
| Drawing more | hourly power against the motor's own model of power vs output | daily loaded-power reduction less one baseline standard error, applied to equivalent hours and net of prior shortfalls |

**Alignment repairs on motors that track production.** Send one synchronized hourly count on the same line throughout baseline and follow-up. KAAN checks for a reproducible power response across at least 14 complete days. It then requires 20 eligible follow-up days at repeated production levels. Each comparison must show a sustained decrease at the same rate. Credit covers observed loaded time only. Insufficient evidence can leave real savings unverified. See the [comparison rules and their limits](PRODUCTION_MATCHING_AUDIT.md).

**Later verification.** Clearly separated readings also need an abrupt change in power relative to expected output. When 120 complete historical production days are available at service, an unpaid order may stay pending for a single comparison after 120 follow-up production days. Six pairs of periods must show reductions, with allowance for persistence and adverse days. The [audit](PERSISTENT_NOISE_AUDIT.md) describes the tradeoff for high-noise sites.

**Meter uncertainty.** A change that coincides with service is stronger evidence than a gradual drift. The matched check now considers timing as well as repeated production levels. The dashboard and printable report include measurement diagnostics. The optional asset field `alignment_drift_kw` is a nonnegative upper bound in kW on the difference in meter bias across service. Establish it independently at the relevant operating loads. With a positive bound KAAN subtracts it from each matched comparison and withholds power-only alignment credit when a production comparison is unavailable. Omitting this field leaves the actual drift unknown. See the [audit and setup guidance](MEASUREMENT_UNCERTAINTY.md).

**Power-only alignment repairs.** Require five or more eligible days on each side of the repair. Before ten follow-up days, the confirmation test uses at least the baseline variance for the post-repair sample. Daily credits remain pending until a sustained drop is confirmed. After 20 eligible post-repair days without confirmation the work order expires without credit. The reference on B1 in the example comes from synthetic data. **Remove the asset's `alignment_reference` for field use** unless independent comparable data are available. The [audit](CREDIT_AUDIT.md) describes the optional values and the limitations for small repairs.

When daily readings move together, strong confirmation requires replication. The day-14 limited review checks two separate weeks. Day 18 can release a fraction of withheld energy within the existing limit if another four-day comparison supports it. Day 20 allows a final review only when the original strong test was met at least once. Only an outstanding difference can be released. Check the evidence and original interval when reconciling these entries.

The demo's optional site-level `overrun_profile` is a synthetic histogram of natural run lengths. **Omit this setting on site until comparable measurements exist.** For long-tailed histories this can lower the credited idle time. Only the demo and example configuration enable `allow_restoration` inside the profile. Leave it absent or false unless an independent survey represents local stopping patterns. In early stops with a supported median and unusually low local mean, a comparable survey may restore part of the allowance up to the raw local mean. The reference is the mean residual time of runs still active at the same elapsed minute.

The optional site setting `typical_overrun_min` is the median **total** duration of comparable natural overruns. The demo assumes 45 minutes. Omit it or use null when no commissioning evidence exists. With adequate measured support, the estimate may move either way by up to one standard error, within the observed mean. See the [calculation and validation](CREDIT_AUDIT.md).

**Health, from one 45-byte packet per capture**

| Rule | Source |
| --- | --- |
| Vibration zone C or D, with a 1x / 2x diagnosis (unbalance or misalignment) | Screening bands based on ISO 20816-3 above 15 kW, project bands at 15 kW and legacy Class I below |
| Bearing wear: envelope-spectrum peak at BPFO, BPFI or BSF above 3.2x the background | Bearing geometry; simulation A puts the 1% false-alarm point at 2.7 |
| Temperature above 85 °C, or 15 °C above the motor's own normal | |
| Anomaly score 0 to 100 against the motor's own two-week baseline | Robust z-score on six features |

Every alert needs **three hits in a row**. During the 14-day baseline the gateway measures and
changes nothing: energy alerts start on day 15; health alerts fire from day 1.

**Idle stops require two pieces of evidence.** A nonblank operator name and a metered
stop must arrive within 15 site minutes of one another. The name is self-reported.
The gateway holds the estimate until the first restart, missing reading or expected
end. Only observed off minutes count. A late reading may restore a consumption
total but does not extend a credit. Daily repair and leak comparisons use a separate
method. A peak shift can reduce costs without reducing energy.

## For the auditor or lender

Open **Savings**, then *Verification report*. The printable report covers the claim, the
baseline, every cause with how it is measured, every alert including the ones that saved nothing,
who confirmed what, and the hash of the last ledger row.

Keep the dated report independently. Download its matching CSV, replace HEAD_HASH with the full 64-character hash from that saved report, then run

```bash
python tools/verify_ledger.py kaan_mv_ledger.csv HEAD_HASH
```

The verifier uses only standard Python. A consistent chain alone cannot detect a
removed suffix. The retained hash pins the snapshot. Neither check authenticates
the operator or proves the energy estimate.

## Results from this code

Historical comparison with the original presentation. For current reporting use [the pooled table](FACTORY_RESULTS.md) and [packet-level bearing results](SOFTWARE_VERIFICATION.md#bearing-results).

| | Deck | This prototype |
| --- | --- | --- |
| **A.** IIS3DWB single captures | 64% at 0.03 g, 100% from 0.05 g | 88% at 0.03 g, 100% from 0.05 g |
| **A.** MPU6050 single captures | 61% at 0.8 g, 100% at 1.2 g, about 24x stronger knocks | 57% at 0.8 g, 98% at 1.2 g, 100% at 1.6 g, about 32x |
| **A.** Velocity RMS change at a 2 g fault | under 2% | +3.3% |
| **B.** Plant twin baseline | 732 MWh/yr, compressors 24.9%, non-productive 7.1% | 736 MWh/yr, 24.4%, 6.8% |
| **B.** Energy per unit fell (median) | 2.9% / 5.2% | 3.2% / 6.1% |
| **B.** Before/after kWh per unit, how far off (90th pct) | 207% / 105% | 209% / 109% |
| **B.** Per-event ledger, how far off (90th pct) | 3.6% / 4.3% | **3.55% / 2.79%** on seeds 1000–1039 |
| Impact model (slide 10) | 16.2 to 39.6 MWh, ₹1.39 to 4.30 lakh net, 1.7 to 8.6 months | Energy alone after fee ₹75,600 or ₹2,62,800. Illustrative ₹80,000–1,40,000 kit pays back in 12.7–22.2 or 3.7–6.4 months |
| Health-node battery | 1.5 to 6 years | Board estimate pending measured currents at the chosen interval |

The table above uses only the original cohort. See the [nine-cohort ledger study](FACTORY_RESULTS.md)
and [operator checklist design](COMPRESSOR_AND_ALERTS.md).
Across 720 active factory cases, total excess was 1,027.65 kWh, and P90 absolute error was 3.06%. All 360 controls earned zero. The demo uses the opt-in duration adjustment. Leave it disabled for field use until independently validated.
The [repair audit](CREDIT_AUDIT.md) compares matched work orders under independent and correlated noise. At correlation 0.5 the 20-day screen accepted 429 of 10,000 ineffective repairs, down from 446. The stricter checks can still miss genuine repairs. No field measurements were used.
Across all 720 active cases the median workload was 161 checklist cards representing 978 individual motor events.
The /api/alerts response keeps the individual open events and adds cards.
Every motor must still be confirmed separately.

The bearing replay produced 11 alerts in 33 three-capture groups at 0.03 g
and 33 in 33 at 0.05 g. The single-capture study uses a different cutoff.

The plant twin's motor loadings and air demand were tuned so its baseline matches the deck's
stated plant (732 MWh/yr, 24.9%, 7.1%). Its outputs were not tuned.

## Interfaces

**Node ingest (HTTP, JSON)**

| Endpoint | Body | Sent by |
| --- | --- | --- |
| `POST /ingest/energy` | `{"node": "PN-A", "readings": [{"ch": 0, "w": 4120, "var": 2510, "pf": 0.85, "v": 236.1, "a": 20.5}]}` | panel energy node, every 10 s |
| `POST /ingest/health` | `{"packet": "<45 bytes as hex or base64>", "rssi": -92, "snr": 7.5}` | LoRa receiver via `tools/lora_bridge.py` |
| `POST /ingest/production` | `{"t": 480, "units": 118}` | ERP export or a counter, hourly |
| `POST /api/ack` | `{"id": 12, "by": "Ravi"}` | the phone, when someone taps Done |

The panel node sends what one ATM90E32 phase measures (watts, vars, PF, volts, amps on input `ch`, 0 to 5) and
knows nothing about motors. The gateway maps (node, input) to a motor from `panel` and `channel` in the site file,
so a crossed cable is fixed on the installer page, not by reflashing. Motor kW is |w| x 3 / 1000 (one CT per
motor, balanced load). The old `{"asset_id", "kw", "pf"}` form is still accepted.

Readings may carry `t` (minutes since the site epoch), `ts` (Unix seconds) or nothing (stamped on
receipt; `age_s` backdates buffered readings). A reading for a minute the gateway already closed is booked into
that day's energy if the motor's meter was silent that minute (the node's offline buffer), and never raises an alert.

**Other pages and calls:** `GET /setup`, `/commission`, `/labels` (`?base=http://...` sets the address in the QR
codes), `/floor` (`?lang=ta`, `?gate=off`), `/m/<motor>` (the QR target), `/api/commission`, `/api/floor`,
`/api/summary`; `POST /api/commission/swap`, `/api/commission/ct`, `/api/commission/signoff`. With
`run_gateway.py --site`, swaps, CT changes and the sign-off are saved back to the site file.

**Modbus TCP, read-only, port 5020** (function codes 3 and 4; every write is refused)

| Register | Value |
| --- | --- |
| 0 | magic 0x4B41 |
| 2 to 5 | number of motors, site day, minute of day, mode (0 production, 1 break, 2 shut) |
| 6-7, 8-9 | site kW x100, kWh today x10 |
| 10 | energy-per-unit index x10, verified (1000 = baseline) |
| 11-12, 13-14 | verified kWh saved x10, verified kg CO2 |
| 15 | open alerts |
| 100 + 20n | motor n: state, kW x100, PF x1000, kWh x10 (2), non-productive kWh x10 (2), saved kWh x10 (2), health index, anomaly score, velocity mm/s x100, ISO zone 1 to 4, bearing °C x10, envelope ratio x100, open alerts, rated kW x10 |

**OPC UA, optional, port 4840:** the same values with names under `Objects/KAAN`. Checked with an
OPC UA client during development, but not part of the automated tests; writes are refused. Not tested against Power Monitoring Expert or a Panel Server.

**The health packet** is 45 bytes. The point-to-point LoRa format is defined in
`kaan/packet.py` and `firmware/common/kaan_packet.c`. Radio performance and deployment requirements still need review.

## Firmware and bench bring-up

`firmware/common` is plain C99. It streams a 2-second capture through two decimating paths, so
the capture never sits in RAM (96 kB of state). On a PC it matches the Python reference within
1% on acceleration RMS and kurtosis, 2% on velocity and 5% on band energy, and makes the same
alarm decision on all seven test captures.

The three industrial sketches are a starting point, written from datasheets and library documentation. They parse
without warnings under `g++ -Wall -Wextra` against the stand-in headers in
`firmware/host_test/stubs`. Those headers were written by hand to match what the sketches call, so
this catches mistakes in our code and nothing more: the first PlatformIO build may still show a
signature that differs in the real library.

| Sketch | Board assumed | First things to check on the bench |
| --- | --- | --- |
| `health_node` | Heltec WiFi LoRa 32 V3 (ESP32-S3 + SX1262) + IIS3DWB breakout | WHO_AM_I reads 0x7B; no FIFO overruns over 2 s; pin numbers; sleep current |
| `panel_node` | ESP32 + 2x ATM90E32 (CircuitSetup 6-channel layout) | voltage and CT gains against a reference meter; CT direction; Wi-Fi to the gateway |
| `lora_receiver` | Heltec WiFi LoRa 32 V3 on the gateway's USB port | packets arrive; RSSI across the shop floor |

The prototype gates from the deck, and where each will be measured:

1. **Seeded faults detected.** Bench rig, then `python run_gateway.py` with the real health node.
2. **Metered kW within ±2% of a reference meter.** Calibrate `VOLTAGE_GAIN` and `CT_GAIN` in
   `panel_node/src/main.cpp` per channel. One CT per motor assumes a balanced load.
3. **Battery life of a year or more, from measured current.** Put the measured currents into
   a board-specific model of the complete duty cycle, including radio overhead and sleep. See `docs/HARDWARE_REVIEW.md`, which also covers mounting, CT safety, the voltage
   reference, antennas through a steel panel and the gateway's clock, UPS and storage.

The panel node goes inside a starter panel. It must be fitted de-energised by a licensed
electrician (CEA Safety Regulations 2023). It only measures.

## Known limits

- `run_gateway.py` saves its state every minute and resumes after a restart or a power cut, with
  the baseline and ledger intact. Up to a minute of readings before a hard power cut is lost. The
  demo (`run_demo.py`) starts from Day 1 by default. The container uses `--start-day 22`.
- Changing the site file means a new baseline (`--fresh`): motors cannot be added mid-run yet.
- One site, one production line, one shift calendar. Holidays are not modelled.
- The Hindi and Tamil text was written for the prototype and needs a native-speaking technician
  to read it before the pilot.
- The health node sends plain LoRa point to point, not LoRaWAN, and packets are not encrypted.
- The web app has no login. Workspaces only choose the home page and shortcuts; they do not limit what a
  person can see or do. It asks for a name before the first Done and records it in the ledger, but does not
  check who is typing. It is meant for the gateway's own Wi-Fi.
- The web app can be added to a phone's home screen. A full offline install needs HTTPS, which
  the gateway does not serve yet.
- No cloud, no multi-site view and no native app. The deck places cluster benchmarks at 10 sites
  or more; none of that is needed to pass the prototype or pilot gates.
- Text messages are one segment each (160 characters in English, 70 in Hindi or Tamil) and are cut to fit.
  Each person gets at most 4 an hour and 12 a day, and the same alert on the same motor at most once in 12 hours.
  Alerts of the same kind at the same moment go out as one message. Only a simulated modem has been tested.
- The floor screen uses voices installed on the screen’s computer. Check that a voice is available for the selected language.
- The gateway warns when its clock was never set or jumped, but has no clock battery of its own yet (see
  `docs/HARDWARE_REVIEW.md`).
- Upgrade leads use a flat 30% saving for a drive on a throttled load. That is an assumption to
  confirm with a flow survey, and it is not counted in any saving.

## Assumptions in one place

| | Value | Where |
| --- | --- | --- |
| Electricity, all-in | ₹8.00 per kWh | `kaan/site.py` |
| Evening peak, 18:00 to 22:00 | Illustrative surcharge of ₹1.875 per kWh (25% on ₹7.50). Confirm the site tariff before using this assumption. | `kaan/site.py` |
| Grid emission factor | 0.710 tCO₂ per MWh, Indian grid average including cross-border transfers, FY 2024–25 ([CEA v21, table 4](https://cea.nic.in/api/cdm-report-version/view-pdf/hi/78#page=19)) | `kaan/site.py` |
| Shifts | 06:00 to 22:00, six days, six breaks a day | `kaan/site.py` |
| Habits | left on in 70% of breaks; overruns on 35% of days; utilities on overnight 20% of nights; leaks 30% of air demand | `kaan/twin/plant.py` |
| Baseline | 14 days, nothing changed | `kaan/site.py` |
| Alert | three hits in a row | `kaan/gateway/engine.py` |
