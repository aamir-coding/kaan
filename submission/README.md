# Phase 2 · submission evidence and handoff

**Hardware Prototype · Smart Manufacturing · 30 December 2026**

The hardware prototype is a 12 V fan and a working local gateway. [Three physical runs](../hardware/sessions/2026-12-29-evening/README.md) demonstrate the stop rule. The [guided tour](../docs/GATEWAY.md#guided-tour) keeps the real fan, worked example and simulated factory distinct. The [release check](../docs/RELEASE_CHECK.md) records 268 passing tests and the session replay. The industrial sensing kit has yet to be built and validated.

The portal lists **31 December 2026 at 23:59 IST** as the deadline. Confirm the final receipt in the portal. Repository files and access checks cannot establish submission status.

## What to use

| Portal item | Current evidence | Before submitting |
|---|---|---|
| Project and technology | [KAAN](../README.md), [operating guide](../docs/GATEWAY.md), [hardware](../hardware/README.md) | Separate gateway software, FAN1 and the industrial roadmap. |
| Solution architecture | [PNG](KAAN_architecture.png) | Confirm the diagram distinguishes DC bench evidence, factory simulation and planned industrial nodes. |
| Screenshots or photos | [Earlier simulation gallery](screenshots/) | Use the current application and separately labelled FAN1 evidence in the submission ZIP. Exclude private logs and personal information. |
| Source | [Repository](https://github.com/aamir-coding/kaan) | Arrange authorised reviewer access and independently test it. A private URL alone gives no access. |
| Live software | Local demo instructions and container files | Check the actual hosted version, its controls and access before listing a URL. A running older version may differ. |
| Video · 3–5 minutes | [Physical results](../hardware/sessions/2026-12-29-evening/README.md) and [earlier bench narration](FAN1_DEMO.md) | Mark any time compression and replay, explain the assisted click and distinguish simulated factory results. Verify playback and permissions. |
| Presentation · PDF, up to 15 slides | [Historical design material](archive/) | Use the current Phase 2 PDF with the three measured trials. Keep earlier designs for traceability. |
| Impact and rollout | [Current financial scenarios](../sims/results/impact.txt), [results](../docs/FACTORY_RESULTS.md) | Distinguish hypothetical pricing, actual bench spend and field targets. |
| Team and registration | [Provenance](../PROVENANCE.md) and [official terms](https://www.yuvayodhatech.com/terms) | Confirm permitted assistance, attribution, team details, [Talent Community registration](https://careers.se.com/event-5999/talentcommunity/form?lang=en-US) and final receipt. |

## Evidence for the form

**Problem and users.** [BEE Line, issue 31, p. 16](https://beeindia.gov.in/WriteReadData/L45218/6083146726462641.pdf#page=16) puts three-phase induction motors at nearly 70% of industrial electricity use. The [BEE–UNIDO Coimbatore case](https://sidhiee.beeindia.gov.in/images/DigitalLibrary/637877784475309189.pdf) reports 90,000 kWh of annualised savings from fitting a variable-frequency drive to a 100 hp compressor. That external project illustrates why motor-level evidence matters. KAAN has no field savings result.

**What is distinctive.** Stop savings require both named action and supporting meter data. A restart limits the claim. Simultaneous idle alarms appear together but each motor retains its own confirmation. Repair estimates consider production mix, timing and uncertainty. Read-only Modbus TCP and optional OPC UA provide an integration path. EcoStruxure compatibility is still a pilot test.

**Primary outcome.** In 720 simulated intervention runs across 360 factory seeds, the 90th percentile of absolute error against simulated avoided kWh was 3.06%. Comparing energy per unit before and after gave 172.14% on the same runs. All 360 no-action controls credited zero. Thirteen interventions exceeded true savings by more than 1%. Median energy per unit fell 3.22% and 6.01% under the two behavior assumptions. [Method and row-level inputs](../docs/FACTORY_RESULTS.md)

**Scope.** At 0.03 g the synthetic bearing feature passed in 88/100 captures. The operational gateway alerted in 11/33 three-capture groups. At 0.05 g it alerted in 33/33 groups. No field sensitivity is established. In the repair studies, even an independent meter could track the same unobserved load movement. Limited evidence can withhold genuine savings. FAN1 tested stop verification on one DC load. See the physical bench results below.

**Actual spend and commercial assumptions.** The [physical FAN1 build](../hardware/README.md#actual-spend-and-original-plan) cost ₹1,500 including ₹200 for eight spacers. Estimated industrial delivery before support is ₹77,700–1,35,800 per site. At a reference 720 MWh/year and ₹8/kWh, modelled reductions of 2.25% and 5.5% imply 16.2 and 39.6 MWh/year. At ₹300 per motor per month for 15 motors the annual fee is ₹54,000. Energy-only annual net value is ₹75,600 and ₹2,62,800 respectively. An illustrative, unquoted ₹80,000–1,40,000 installation gives simple payback of 12.7–22.2 or 3.7–6.4 months. The [CEA FY 2024–25 grid average including cross-border transfers, Table 4](https://cea.nic.in/api/cdm-report-version/view-pdf/hi/78#page=19), is 0.710 tCO₂/MWh. Using it gives indicative reductions of 11.5 and 28.1 tCO₂/year. The model excludes maintenance and time-of-day benefits from these figures.

**Rollout.** Resolve the recorded startup dips and compare FAN1 with an independent reference, then validate an industrial sensing chain against reference instruments under supervision. Proposed pilot targets include a 14-day baseline, eight weeks of observation, at least 2% lower energy per unit and measured operator participation. Agree on a comparison method that adjusts for production and load before quoting savings accuracy. Test readout with a Schneider environment. Seek partner and auditor feedback before expanding to a cluster. No partnership, scheme eligibility or finance approval is implied.

## Physical bench results

In three physical USB trials we measured 0.48667 Wh with the fan running for a 15-minute break, 0.16238 Wh with an acknowledged stop, and 0.16391 Wh with a stop alone. KAAN credited 0.32373 Wh only for the acknowledged stop. The operator switched the load by hand and authorized software to click Done. The same sensor supplied both runs and the estimate. These data do not establish independent accuracy. The setup recorded startup dips before the measured intervals.

## Phase 2 film

The 4 min 16 s team cut has English captions throughout. The product shots show the assembled bench on 30 December. Physical trial screens come from 29 December and include accelerated playback and held results. The separate [bench guide](FAN1_DEMO.md) covers the earlier 3 min 30 s recording.

| Video time | What to look for |
|---|---|
| 0:00–1:05 | Simulated factory, motor detail, multilingual views and alert logic. |
| 1:05–1:27 | The guided example checks the acknowledgement and stop separately. |
| 1:27–1:58 | Physical FAN1 sensor, USB link and trial timing. |
| 1:58–2:48 | Three USB captures at 16×. The two stops have different ledger outcomes. |
| 2:48–3:13 | Recorded trace, exports and read-only integration. |
| 3:13–3:49 | Simulated energy reductions, error distribution and unresolved overestimation. |
| 3:49–4:16 | Costs, calibration limits and the proposed site pilot. |

## Packaging

Use `python tools/pack_gallery.py` to package the tracked simulation gallery. It is a regression fixture. For the portal, use the reviewed current screenshots, approved photographs and final presentation. Check every file in the upload ZIP. Keep the application draft, original videos, purchase records and private account details outside Git.
