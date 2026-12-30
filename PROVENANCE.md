# Project provenance and distribution

KAAN is the team's Yuva Yodha Smart Manufacturing entry. The Phase 2 handoff identifies Anjan Srivathsav Garudadri, Chirag G K, Aamir Mohammed Khan and K M Vinayak Ram, M S Ramaiah University of Applied Sciences. The original project description, software and presentation formed the starting point for this consolidation.

The team supplied a working folder without a Git history, an initial technical review, thirteen subsequent software checkpoints and the FAN1 materials. The [engineering record](docs/HISTORY.md) links revisions to the evidence behind each change. Import authorship identifies the account doing the consolidation. It does not assign all development to one person.

AI assistance contributed to the review, code changes, testing, firmware preparation, documentation and repository consolidation. The team is responsible for reviewing and explaining the work, checking permitted assistance and making any required disclosures before submission. Confirm the applicable [competition terms](https://www.yuvayodhatech.com/terms) with the organizer.

The team specified FAN1 and obtained assembly assistance. The [28 December equipment record](hardware/sessions/2026-12-28/README.md) identifies the board and sensor. The [29 December session](hardware/sessions/2026-12-29-evening/README.md) includes three physical recordings. The operator moved the switch manually and authorised browser automation to click Done in one trial. An independent meter comparison and the ten-cycle reliability check remain open. The startup transient remains unexplained.

Development was shared across the four team members. For the presentation, Anjan covers architecture and rollout, Aamir covers simulations and analytics, Chirag covers embedded systems, and Vinayak covers the gateway and application. These are presentation topics, with shared responsibility for the complete project.

## Components

- Python standard library, [NumPy](https://numpy.org/), [SciPy](https://scipy.org/) and [pySerial](https://pyserial.readthedocs.io/). [asyncua](https://github.com/FreeOpcUa/opcua-asyncio) is optional.
- The fan build uses [Espressif Arduino-ESP32 2.0.17](https://github.com/espressif/arduino-esp32/tree/2.0.17), Wire, the supplied boot components and ESP-IDF dependencies. See upstream for LGPL terms and individual component notices. The [fan guide](bench/README.md) documents the rebuild. The optional external loader uses [esptool 4.5.1](https://github.com/espressif/esptool/tree/v4.5.1). The diagnostic sketch uses [Adafruit INA219](https://github.com/adafruit/Adafruit_INA219).
- Consult each industrial sketch's PlatformIO manifest before building. The common C implementation and stand-in host headers are separate from target library validation.
- Hardware renderings in earlier presentation assets are concept illustrations. The factory dashboard, simulated bearing study and industrial savings comparisons use generated data. FAN1 replay uses physical measurements from one DC fan. No customer production data or factory field results are included.

The repository is private. No open-source license has been selected. Retain upstream notices and review team rights, binary redistribution obligations, project attribution and privacy before changing visibility or distributing materials. The local Windows kit and its third-party executables remain outside this repository.
