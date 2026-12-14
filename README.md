# HE split keyboard

A DIY wired split keyboard with Hall-effect sensing, built around Gateron Low Profile
Magnetic Jade switches (KS-33C) and a Voyager-style layout: 26 keys per half (6 × 4 plus
2 thumb keys). Each key has a DRV5055 Hall sensor on the underside of the PCB, read through
analog multiplexers by an RP2040-Zero. The firmware will be a port of the Boardloaf-HE /
TrueStrike42 QMK fork.

## Left-half PCB

| Top (switch side) | Bottom (sensors, muxes) |
|---|---|
| ![Left-half PCB, top, with ground pour](docs/images/left-half-top-pour.png) | ![Left-half PCB, bottom, with ground pour](docs/images/left-half-bottom-pour.png) |
| ![Left-half PCB, top](docs/images/left-half-top.png) | ![Left-half PCB, bottom](docs/images/left-half-bottom.png) |

Copper layers in KiCad's colours: red is the top layer (F.Cu), blue the bottom (B.Cu). The
bottom views are mirrored, as seen from below. The first row shows the board as it will be
made, with GND poured on both layers; the second hides the pours so the traces show. The right half will be a mirrored copy and isn't laid out yet.

## Status

| Part | State |
|---|---|
| Sensor test rig (Part A) | Firmware, logger and jig written; waiting on parts |
| Sensor test strip PCB | Routed, DRC clean, fab zip ready; not ordered yet |
| Left-half PCB | Schematic, placement, outline and routing done (ERC/DRC clean), fab zip ready; held until the test strip checks noise, crosstalk and sensor current |
| Firmware | Not started (gate 2 in the plan) |
| Right half, plate, case | Not started |

## Repo layout

| Path | What's there |
|---|---|
| [`part-a/`](part-a/README.md) | Sensor test rig: Pico MicroPython firmware, PC sweep logger, drill template and depth gauges |
| [`left-half/BOM.md`](left-half/BOM.md) | Parts list and ordering plan for the left half |
| [`pcb/README.md`](pcb/README.md) | KiCad libraries, the key footprint and the test-strip walkthrough |
| [`pcb/PLAN-left-half.md`](pcb/PLAN-left-half.md) | Left-half design: architecture, pin map, key geometry, routing notes, gates before ordering |
| `pcb/lib/` | Custom footprints (switch + sensor, RP2040-Zero) and symbols |
| `pcb/test-strip/` | 3-key board for sensor tests (noise, crosstalk, current), with offsets of 4.1, 4.3 and 4.8 mm as a cross-check |
| `pcb/left-half/` | The left-half KiCad project |
| `pcb/tools/` | Scripts that generate the footprints, schematic, placement, routing and the 1:1 print |
| [`docs/print/layout-1to1.pdf`](docs/print/layout-1to1.pdf) | 1:1 print of both halves with keycap outlines, for a paper mock-up (US Letter, print at 100%) |

## Hardware

- **Switches:** Gateron LP Magnetic Jade, 19.05 mm pitch
- **Sensors:** DRV5055A3 (SOT-23) on the bottom, 4.30 mm south of each switch centre
- **MCU:** Waveshare RP2040-Zero (USB-C on the module)
- **Muxes:** 4 × 74HC4051 into GP26–GP29
- **Split link:** a second USB-C socket used as a plain cable (serial on GP14, 5 V shared); any USB 2.0 C-to-C data cable
- **PCB:** 2 layers, 1.6 mm, all SMD parts on the bottom side

Use brass standoffs and non-magnetic screws to avoid interference with sensors.

## Tools

- KiCad 10 (the scripts in `pcb/tools/` run with KiCad's bundled Python; see the plan for
  the exact commands)
- Freerouting CLI for autorouting
- Python 3 with pyserial and matplotlib for the sweep logger
- MicroPython on a Raspberry Pi Pico for the test rig
- OpenSCAD for the depth gauges

Fab outputs (`fab/` folders) are generated locally and not committed.

## Credits

The key layout follows the ZSA Voyager. This is an independent project, not affiliated
with ZSA.
