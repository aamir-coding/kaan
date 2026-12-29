# Phase 2 · submission working file

**Working Software · Smart Manufacturing · 29 December 2026**

This is a preparation checkpoint. A 3 min 56 s local video draft uses recorded hardware and clearly labelled simulation. The application, video link, slide deck and hosted deployment still need review. Confirm the Phase 2 cutoff in the team's authenticated portal. Keep an independent copy before editing the application.

## What to use

| Portal item | Current evidence | Before submitting |
|---|---|---|
| Project and technology | [KAAN](../README.md), [operating guide](../docs/GATEWAY.md), [hardware](../hardware/README.md) | Separate gateway software, FAN1 and the industrial roadmap. |
| Solution architecture | [PNG](KAAN_architecture.png) and [editable HTML](src/architecture.html) | Update the hardware status only after recorded tests. |
| Screenshots or photos | [17 refreshed screenshots](screenshots/) of the simulated plant | Add labelled, reviewed fan photos if available. Exclude private logs and personal information. |
| Source | [Repository](https://github.com/aamir-coding/kaan) | Private. Arrange authorized reviewer access and independently test it. Replace the previous form link. |
| Live software | Local demo instructions and container files | Check the actual hosted version, its controls and access before listing a URL. A running older version may differ. |
| Video · 3–5 minutes | [Recorded demo, script and data](../hardware/sessions/2026-12-29/README.md) | Review the voiceover and labels, upload the chosen video and verify access from a separate account. |
| Presentation · PDF, up to 15 slides | [Historical design material](archive/) | Rebuild with current evidence and hardware outcome. The archive is superseded. |
| Impact and rollout | [Current financial scenarios](../sims/results/impact.txt), [results](../docs/FACTORY_RESULTS.md) | Distinguish hypothetical pricing, actual bench spend and field targets. |
| Team and registration | [Provenance](../PROVENANCE.md) and [official terms](https://www.yuvayodhatech.com/terms) | Confirm permitted assistance, attribution, team details, [Talent Community registration](https://careers.se.com/event-5999/talentcommunity/form?lang=en-US) and final receipt. |

## Evidence for the form

**Problem and users.** A plant owner sees total consumption. A technician needs a specific motor, a likely cause and a timely action. In the original 40 simulated sites, the median annualised baseline was approximately 736 MWh. Median compressor share was 24.4% and median nonproductive share was 6.8%. These describe the twin. Keep external MSME cost shares, connectivity statistics and industry shares out of the application until the original sources and populations are verified.

**What is distinctive.** Stop savings require both named action and supporting meter data. A restart limits the claim. Simultaneous idle alarms appear together but each motor retains its own confirmation. Repair estimates consider production mix, timing and uncertainty. Read-only Modbus TCP and optional OPC UA provide an integration path. EcoStruxure compatibility is still a pilot test.

**Primary outcome.** In 720 simulated intervention runs across 360 factory seeds, the 90th percentile of absolute error against simulated avoided kWh was 3.06%. Comparing energy per unit before and after gave 172.14% on the same runs. All 360 no-action controls credited zero. Thirteen interventions exceeded true savings by more than 1%. Median energy per unit fell 3.22% and 6.01% under the two behavior assumptions. [Method and row-level inputs](../docs/FACTORY_RESULTS.md)

**Scope.** At 0.03 g the synthetic bearing feature passed in 88/100 captures. The operational gateway alerted in 11/33 three-capture groups. At 0.05 g it alerted in 33/33 groups. No field sensitivity is established. In the repair studies, even an independent meter could track the same unobserved load movement. Limited evidence can withhold genuine savings. FAN1 can test the stop logic at a single DC load.

**Commercial hypothesis.** At a reference 720 MWh/year and ₹8/kWh, modelled savings of 2.25% and 5.5% imply 16.2 and 39.6 MWh/year. At ₹300 per motor per month for 15 motors the annual fee is ₹54,000. Energy-only net value is ₹75,600 and ₹262,800 respectively. An illustrative, unquoted ₹80,000–140,000 installation gives simple payback of 12.7–22.2 or 3.7–6.4 months. Separate maintenance, tariff, sales channel and finance assumptions. At the assumed 0.710 tCO₂/MWh the model gives 11.5 and 28.1 tCO₂/year. These are scenarios, separate from the factory simulation and physical bill of materials.

**Rollout.** Verify FAN1, then validate an industrial sensing chain against reference instruments under supervision. Proposed pilot targets include a 14-day baseline, eight weeks of observation, at least 2% lower energy per unit and measured operator participation. Agree on a comparison method that adjusts for production and load before quoting savings accuracy. Test readout with a Schneider environment. Seek partner and auditor feedback before expanding to a cluster. No partnership, scheme eligibility or finance approval is implied.

## Suggested four-minute demonstration

| Video time | Evidence to show |
|---|---|
| 0:00–0:25 | One bill, several machines. Explain the owner's cost question and the technician's decision. |
| 0:25–1:05 | Label the factory twin. Walk from an idle checklist to one motor, the right language and a named action. |
| 1:05–2:20 | If verified, show the guarded fan, live watts, alert, Done, measured stop and result. Label the time cuts and compare both zero-credit trials. If pending, clearly label synthetic rehearsal and report the limitation. |
| 2:20–2:55 | Show the matched report and ledger export. Explain how a restart shortens the estimate. |
| 2:55–3:35 | Show the nine-cohort simulation, controls and remaining over-credit. Explain why some small repairs remain unresolved. |
| 3:35–4:00 | Separate bench results from pilot targets. Request an industrial reference test and interoperability session. |

## Packaging

Use `python tools/pack_gallery.py` to package the tracked gallery without rerunning the twin. For a new set run `python tools/capture_screenshots.py` in a disposable clone with Chrome or Edge and spare ports 8055 and 5055. This capture tool replaces the gallery and starts its own simulator. Inspect the results before accepting the new images. The PNG is generated from `submission/src/architecture.html` at 1600 × 1000. Keep the local form, recordings and original bills outside Git.
