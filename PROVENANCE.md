# Project provenance and distribution

KAAN is the team's Yuva Yodha Smart Manufacturing entry. The Phase 2 handoff identifies Anjan Srivathsav Garudadri, Chirag G K, Aamir Mohammed Khan and K M Vinayak Ram, M S Ramaiah University of Applied Sciences. The original project description, software and presentation formed the starting point for this consolidation.

The team supplied a working folder without a Git history, an initial technical review, thirteen subsequent software checkpoints and the FAN1 materials. The [engineering record](docs/HISTORY.md) links revisions to the evidence behind each change. Import authorship identifies the account doing the consolidation. It does not assign all development to one person.

AI assistance contributed to the review, code changes, testing, firmware preparation, documentation and repository consolidation. The team is responsible for reviewing and explaining the work, checking permitted assistance and making any required disclosures before submission. Confirm the applicable [competition terms](https://www.yuvayodhatech.com/terms) with the organizer.

The FAN1 documentation describes the team's design and intended test procedure. Physical assembly is reported complete. Board identity, workmanship, measurements and performance require on-site confirmation. Record external contributions where the competition requests them.

## Components

- Python standard library, [NumPy](https://numpy.org/), [SciPy](https://scipy.org/) and [pySerial](https://pyserial.readthedocs.io/). [asyncua](https://github.com/FreeOpcUa/opcua-asyncio) is optional.
- The fan build uses [Espressif Arduino-ESP32 2.0.17](https://github.com/espressif/arduino-esp32/tree/2.0.17), Wire, the supplied boot components and ESP-IDF dependencies. See upstream for LGPL terms and individual component notices. The [fan guide](bench/README.md) documents the rebuild. The optional external loader uses [esptool 4.5.1](https://github.com/espressif/esptool/tree/v4.5.1). The diagnostic sketch uses [Adafruit INA219](https://github.com/adafruit/Adafruit_INA219).
- Consult each industrial sketch's PlatformIO manifest before building. The common C implementation and stand-in host headers are separate from target library validation.
- Hardware renderings in the presentation assets are concept illustrations. Dashboard screenshots show synthetic inputs. No measured production data or physical fan results are included.

The repository is private. No open-source license has been selected. Retain upstream notices and review team rights, binary redistribution obligations, project attribution and privacy before changing visibility or distributing materials. The local Windows kit and its third-party executables remain outside this repository.
