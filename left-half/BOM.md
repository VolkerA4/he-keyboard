# Left half: bill of materials

Wired split, Voyager-style layout, 26 keys per half, Gateron LP Magnetic Jade (KS-33C).
Strategy: order the long-lead parts now, run the Part A sensor tests while they ship,
and order the PCB only after those tests confirm the footprint.

Prices are rough single-quantity estimates. Check them, and check stock, when ordering.

## Long lead (order now)

| Item | Qty | Notes | ~Cost |
|---|---|---|---|
| Gateron LP Magnetic Jade, 70-pack | 1 | Covers both halves (52) plus spares | $56 |
| Low-profile MX-stem keycaps, 1u | ~30, or a full set | Must fit a 14.6 mm housing at your key pitch. Confirm the Voyager layout is all 1u (if so, no stabilizers). | $30–80 |

Before ordering: check whether the NuPhy Air60 HE uses this same switch. If it does,
its switches can start Part A right away and its keycaps are known to fit.

## Fast (DigiKey / Mouser)

| Item | Qty | Notes | ~Cost |
|---|---|---|---|
| DRV5055A3QDBZR | 35 | 26 + spares. Main pick: ±85 mT covers the switch's ~68 mT | $35 |
| DRV5055A2QDBZR | 5 | Comparison only | $5 |
| DRV5055A4QDBZR | 5 | Comparison only (fallback if A3 clips) | $5 |
| RP2040-Zero (Waveshare) | 2 | One per half. The module avoids designing USB, crystal and flash circuitry | $10 |
| 74HC4051 (TSSOP-16 or SOIC-16) | 5 | 4 cover 26 sensors (7 channels each), plus 1 spare. Matches the Boardloaf-HE firmware; see `pcb/PLAN-left-half.md` | $3 |
| 0.1 µF ceramic caps, 0603/0805 | 50 | Sensor and mux decoupling | $3 |
| USB-C socket HRO TYPE-C-31-M-12 (16-pin) | 3 | Split link socket, one per half plus a spare. LCSC C165948. Footprint `USB_C_Receptacle_HRO_TYPE-C-31-M-12` | $1 |
| PTC resettable fuse, 1206, 500 mA hold | 3 | On the link's 5 V, one per half plus a spare | $1 |
| USB-C to C cable, USB 2.0 data | 1 | Joins the halves. Short (~30 cm); charge-only cables have no data wires and won't work | $5 |
| USB-C cable to PC | 1 | Probably already owned | — |

-Q1 (automotive) DRV5055 variants also work if the plain parts are out of stock.

## Part A test kit (skip what the NuPhy covers)

| Item | Qty | Notes |
|---|---|---|
| Raspberry Pi Pico H (non-W) | 1 | Pre-soldered headers. The low-noise setting needs a non-W |
| Micro-USB data cable | 1 | The Pico uses micro-USB, not USB-C |
| SOT-23 to DIP adapters | ~10 | Or solder fine wire straight to the parts |
| Perfboard or 1.6 mm FR4 blank, ~70 × 40 mm | 1 | 1.6 mm thick, to match the real PCB |
| Drill bits: 0.8, 1.7, 5.2 mm | 1 each | 13/64″ (5.16 mm) is fine for 5.2 mm |
| Digital calipers | 1 | For stem height and checking the gauges |
| Hot glue / CA glue, Kapton tape, 28–30 AWG wire | — | |
| 74HC4051 in DIP-16 | 2 | Breadboard mux for porting the firmware before the PCB exists (gate 2 in the PCB plan) |

## Order later (fast turnaround)

- **PCB and 1.2 mm plate (JLCPCB):** after the Part A results. JLC can also assemble the SMD
  parts; check their catalogue first, since that may replace the sensors, muxes and caps above.
- **Sensor test strips:** add to the same JLC order. Footprints with the sensor at 4.1, 4.3
  and 4.8 mm from centre. 4.3 mm is settled (spec drawing plus a NuPhy measurement), so the
  other two are just a cross-check; the strip's main job is now noise, crosstalk and current.
- **Case:** after the PCB, likely 3D-printed.

## Rough total

Long-lead + fast parts: about $160–210 for the left half (most of it switches and keycaps,
which also cover the right half). The PCB, plate and case come out of the remaining budget.
