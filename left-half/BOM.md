# Left half: bill of materials

Wired split, Voyager-style layout, 26 keys per half, Gateron LP Magnetic Jade (KS-33C).

Plan:
- **Switches and keycaps** come out of the NuPhy Air60 HE.
- **JLCPCB fits the bottom-side SMD parts:** sensors, muxes and their capacitors.
- **You hand-solder the top side:** module, link socket, fuse and a few 0805s.
- **PCB order:** only after the test strip results (gates in `pcb/PLAN-left-half.md`).

Prices are rough estimates; check them, and stock, when ordering. LCSC stock was checked on
2026-12-14.

## From the NuPhy Air60 HE (have)

| Item | Qty | Notes |
|---|---|---|
| Gateron LP Magnetic Jade switches | 52 of its ~64 | 26 per half. Confirmed the same KS-33C the footprint and the 4.3 mm sensor offset are designed for |
| Keycaps, 18.3 mm | 52, including two 1.5u | K26 (lower thumb) takes a 1.5u cap on each half. Gaps checked: at least 0.75 mm between any two caps |

The NuPhy won't work once its switches are out.

## JLCPCB assembly: bottom side, per board

| Ref | Part | LCSC | JLC type | Qty | ~Unit |
|---|---|---|---|---|---|
| K1–K26 | DRV5055A3QDBZR, SOT-23 | C266128 | Extended | 26 | $0.50 |
| U2–U5 | 74HC4051PW,118 (Nexperia), TSSOP-16 | C5645 | Extended | 4 | $0.26 |
| C1–C27, C29, C31, C33 | 100 nF X7R 0805 (YAGEO CC0805KRX7R9BB104) | C49678 | Basic | 30 | $0.01 |

- **Stock:** C266128 had only 127 in stock. That covers two assembled left boards (52); recheck before ordering, and again for the right half. Pre-order is available if it runs out.
- **Fees:** each Extended part adds a one-off fee per order (about $3 each, so about $6 here). JLC assembles a minimum of 2 boards out of the 5 PCBs.
- **Files:** the order needs a BOM and a position (CPL) file. `pcb/tools/jlc_assembly_files.py` writes both into `pcb/left-half/fab/`. It places each sensor at its own pads, not at the switch centre. Check JLC's placement preview: each sensor's single pin (3, GND) must sit on the single pad.

## Hand-soldered: top side (DigiKey / Mouser)

| Ref | Part | Per half | Buy | Notes | ~Cost |
|---|---|---|---|---|---|
| U1 | Waveshare RP2040-Zero | 1 | 2 | One per half | $10 |
| J1 | USB-C socket HRO TYPE-C-31-M-12, 16-pin | 1 | 3 | Link socket. LCSC C165948. 0.5 mm pitch: flux and a fine tip | $1 |
| F1 | PTC resettable fuse, 1206, 500 mA hold, ≥6 V (e.g. Bourns MF-NSMF050-2) | 1 | 3 | On the link's 5 V | $1 |
| R1–R4 | 0 Ω 0805 | 4 | 10 | ADC series resistors (filter option) | $1 |
| R5 | 10 kΩ 0805 | 1 | 5 | Handedness strap | $1 |
| C35 | 10 µF 0805 | 1 | 5 | Bulk decoupling by the module | $1 |
| C28, C30, C32, C34 | 1 nF 0805 | 0 | 10 | Not fitted; only if the ADC filter is needed | $1 |

These top-side parts could also go on the JLC order (C17477, C17414, C15850 are all Basic
parts), but that means paying for two-sided assembly. They're easy 0805s by hand.

## Cables, hardware and supplies

| Item | Qty | Notes | ~Cost |
|---|---|---|---|
| USB-C to C cable, USB 2.0 data | 1 | Joins the halves. Short (~30 cm). Charge-only cables have no data wires and won't work | $5 |
| USB-C cable to PC | 1 | Probably already owned | — |
| M2 brass standoffs | 12 | 6 per half. Height depends on the case | $5 |
| M2 screws, brass or nylon | 24 | Non-magnetic: steel near a sensor shifts its reading | $4 |
| Flux (no-clean), solder wick | — | For the USB-C socket and module | $10 |

## Part A test kit

| Item | Qty | Notes |
|---|---|---|
| Raspberry Pi Pico H (non-W) | 1 | Pre-soldered headers. The low-noise setting needs a non-W. Wires to the test strip's 5-pin header |
| Micro-USB data cable | 1 | The Pico uses micro-USB, not USB-C |
| DRV5055A2QDBZR, DRV5055A4QDBZR | 5 each | Sensitivity comparison on the test strip (hand-soldered) |
| 74HC4051 in DIP-16 | 2 | Breadboard mux for porting the firmware before the PCB exists (gate 2) |
| Breadboard and jumper wires | 1 set | For the mux and Pico |
| Digital calipers | 1 | Have |

The test strip replaces the perfboard jig, so SOT-23 adapters, perfboard and the 0.8/1.7/5.2 mm
drill bits are only needed if you build the jig instead.

-Q1 (automotive) DRV5055 variants also work if the plain parts are out of stock.

## Order sequence

1. **Now (DigiKey / Mouser):** the Part A test kit, plus the hand-soldered parts, cables and hardware above.
2. **Now (JLCPCB):** the sensor test strip (3 keys at 4.1 / 4.3 / 4.8 mm). Its 3 sensors and caps are quick to hand-solder.
3. **After the test strip passes gates 1 and 2:** the left-half PCB with bottom-side assembly. Re-export the fab zip, BOM and CPL first.
4. **Later:** the right half (mirrored placement, same parts), the plate if the test strip shows one is needed, and the case.

## Rough total

- **DigiKey / Mouser (both halves' top parts, test kit, cables, hardware):** about $60–80.
- **JLCPCB left half (5 PCBs, 2 assembled, plus shipping):** about $80–120. Check the live quote; the 136 × 134 mm board is over the cheapest size tier.
- **Saved:** the switches and keycaps (about $90–140) come from the NuPhy.
