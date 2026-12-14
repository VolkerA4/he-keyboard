# Left-half PCB plan

Wired split, 26 keys per half (6 columns × 4 rows + 2 thumb keys), Gateron LP Magnetic Jade,
one DRV5055 per key on the bottom. The right half is the same schematic with a mirrored
placement.

## Architecture

```
26 × HE_Key (DRV5055, B.Cu) ──► 4 × 74HC4051 (8:1 analog mux, 7 ch used each)
                                   │ COM outputs        ▲ S0–S2 shared
                                   ▼                    │
                         RP2040-Zero  GP26–GP29 (ADC)   GP6, GP7, GP8
                                   │ GP14 serial ── TRRS (PJ-320A) ── right half
                                   │ GP15 handedness strap
                                   └ USB-C (on module) ── PC
```

### Why these choices

| Decision | Choice | Reason |
|---|---|---|
| MCU | Waveshare RP2040-Zero module | No USB, crystal or flash circuit to design; Boardloaf-HE uses it |
| Mux | **4 × 74HC4051**, select lines shared | Same scheme as the Boardloaf-HE firmware (3 muxes on GP26–28, select GP6–8). We add a 4th mux on GP29, so the port is mostly config: 4 rows × 7 columns instead of 3 × 6 |
| Sensor | DRV5055A3 (final variant from the test strip) | ±85 mT range at 3.3 V |
| Split link | TRRS, single-wire serial on GP14, handedness on GP15 | Matches the Boardloaf-HE `keyboard.json`. Also route GP13 to the spare TRRS ring for full-duplex later |
| Layers | 2-layer, GND pour both sides | Enough for 26 analog lines. Fall back to 4-layer (cheap at JLC) if routing gets cramped |
| Assembly | All SMD parts on the **bottom** (sensors, muxes, caps); module and TRRS hand-soldered | One-sided JLC assembly is cheapest; 26 SOT-23s by hand is tedious |

This replaces the 2 × CD74HC4067 idea in `left-half/BOM.md`: the 4067 would need a 4th
select line and a different matrix layout in firmware.

### Draft pin map (RP2040-Zero)

| Pin | Use |
|---|---|
| GP26, GP27, GP28, GP29 | ADC ← mux U1–U4 COM |
| GP6, GP7, GP8 | Mux S0, S1, S2 (all four muxes) |
| GP14 | Split serial (TRRS tip) |
| GP13 | Spare second serial wire (TRRS ring 2), for full duplex later |
| GP15 | Handedness: strap to GND on the left PCB, 3V3 on the right |
| 3V3 / GND | Sensors, muxes, TRRS VCC |

Mux enable (/E) tied to GND. Unused mux channel 7 on each mux tied to GND, so a stray read
returns a known value.

**To confirm:** that the RP2040-Zero brings GP29 out to a usable pad. If it doesn't, use
3 × 74HC4051 (24 keys) plus one key on a direct ADC, or 2 × CD74HC4067 with a 4th select line.

### Analog details

- 100 nF at every sensor (as on the test strip), 100 nF per mux, 10 µF bulk near the module.
- Footprints for an optional RC filter at each ADC pin (series 0 Ω fitted, 1 nF to GND not fitted), so filtering can be added without a respin.
- Power: 26 × ~6 mA ≈ 160 mA per half, ~320 mA for both halves through one USB port. Confirm the sensor current (ICC) on the test strip. Power-gating the sensors isn't planned unless that number is worse.
- Polarity: Boardloaf's firmware assumes the reading *falls* when pressed and notes polarity may need a firmware fix. The test strip shows which way the DRV5055 goes.

## Mechanical rules

- **Keep ferromagnetic parts away from sensors**, at least ~10 mm: no steel screws or standoffs near keys (use brass standoffs and A2 stainless or nylon screws). Also no magnets in the case (no magnetic tenting feet). The USB-C shell on the module and the TRRS jack go at the board edge, not between keys.
- Nothing on the bottom under a switch except its own sensor: the 5.2 mm boss hole and the sensor zone take most of the footprint. Muxes go in the gaps at the column ends and near the module.
- Plate: 1.2 mm with 14.0 mm cutouts, *if* the test strip shows the switches need one. The plate-to-PCB spacing also comes from the test strip.
- Mounting: M2 holes between keys, kept clear of sensor zones.

## Key geometry (copied from the ZSA Voyager)

| | Value | Confidence |
|---|---|---|
| Pitch | **19.05 × 19.05 mm** (MX spacing, not Choc) | Confirmed: the bottom plate's main body is 114.4 mm wide = 6 × 19.05 |
| Columns | 6 columns × 4 rows, no missing keys, no splay | QMK `keyboard.json` |
| Column stagger, outer pinky → inner index (upward) | QMK: 0, 0, +0.25, +0.5, +0.25, 0 u. ZSA PDF measured: 0, 0, +0.24, +0.43, +0.08, −0.11 u | Pinky columns agree. QMK rounds to 0.25 u, so the ring and index values are uncertain |
| Thumb keys | Below and inward of the inner column (~1.2 u and ~2.0 u down, ~0.9 u apart), both on a line at **~30°** | Angle well supported: the bottom plate's thumb-arm edge runs at 30.7°, and a review says 30°. Positions approximate |

Sources: `keyboards/zsa/voyager/keyboard.json` in qmk/qmk_firmware, the ZSA Voyager 1:1 PDF,
the danieldk.eu and benfrain.com reviews, and the bottom-plate STL from ZSA's printables page
(`voyager_stl.zip`). ZSA hasn't published PCB files. The STL zip contains only the left and
right bottom plates: they confirm the pitch and the thumb angle, but have no switch cut-outs,
so the ring/index stagger stays an estimate. Settle it by measuring a real Voyager (or a
printed paper mock-up of our layout) before fab.

Copying the layout is fine, including for selling later: key layouts are functional, and
other boards (e.g. the Mechboards Forager) are based on the Voyager layout too. Just don't
use ZSA's name, the "Voyager" name, or their branding.

## Layout approach

1. **Key positions in Ergogen**: Voyager stagger (above), thumb cluster, outline, plate cutouts, at 19.05 mm pitch.
2. **Placement by script**: Ergogen exports key points (`points.yaml`), and a pcbnew script places the HE footprints from them. This reuses the test-strip script approach, so mirroring for the right half is one transform.
3. **Routing in KiCad**: done by hand with the interactive router, with me reviewing. Freerouting is an option for a first pass.
4. Check, as on the test strip: ERC, DRC with schematic parity, 3D view, and drill and outline checks on the Gerbers.

## Schematic structure

Hierarchical sheets:
- `keys`: 26 × HE_Key plus decoupling, grouped by mux
- `mux`: 4 × 74HC4051
- `mcu`: RP2040-Zero, strap, RC footprints
- `split`: TRRS jack

## Gates before ordering the left-half PCB

| # | Gate | Answers |
|---|---|---|
| 1 | Test strip built and measured | Sensor offset (4.1 / 4.3 / 4.8), polarity, noise, crosstalk at 18 mm, sensor current, whether a plate is needed and at what height |
| 2 | Firmware running on the test strip | Port the Boardloaf-HE / TrueStrike42 QMK fork to a 4 × 7 mux config on a Pico with one 74HC4051 on a breadboard. Proves the pin map before the PCB exists |
| 3 | Keycaps in hand, plus a 1:1 paper print of the layout | Keycaps clear each other at 19.05 mm, and the ring/index stagger and thumb positions feel right under your hand |
| 4 | RP2040-Zero GP29 confirmed | Final mux count |
| 5 | Parts at LCSC | JLC assembly of DRV5055A3 and 74HC4051 (TSSOP-16 or SOIC-16) |

## Licences (if selling later)

- Boardloaf-HE hardware is CC BY-SA 4.0: designing this PCB from scratch, rather than copying their KiCad files, keeps it unencumbered.
- The key layout copies the ZSA Voyager. That's fine; avoid the Voyager/ZSA name and branding.
- The firmware is GPL-3.0: selling boards running it is fine, as long as the modified source is published.

## Milestones

1. Test strip arrives → run gates 1 and 2.
2. Ergogen layout and plate outline.
3. Schematic (hierarchical) → ERC.
4. Placement script → routing → DRC.
5. Order the left half (PCB + bottom-side assembly), plus the plate if needed.
6. Mirror for the right half, firmware split test, case.
