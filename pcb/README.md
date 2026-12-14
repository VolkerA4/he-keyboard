# PCB

```
pcb/
  lib/he-keyboard.pretty/   footprints (generated, don't hand-edit)
  lib/he-keyboard.kicad_sym symbols
  tools/gen_footprints.py   regenerates the footprints
  test-strip/               first board: 3 keys, sensor-offset test (create the project here)
```

## The key footprint

Each key is **one symbol + one footprint**: the switch's holes on top and its Hall sensor
on the bottom, at a fixed offset. You place keys, never separate sensors.

| Feature | Value | Source |
|---|---|---|
| Locating pegs | 2× Ø1.70 NPTH, 10.15 mm apart | Gateron spec p4 / p7 |
| Centre hole (housing boss) | Ø5.20 NPTH | p4 / p7 |
| Sensor centre | **4.30 mm south** of the switch centre | p4 dimension; NuPhy Air60 HE measures ~4.2 (below) |
| Sensor | DRV5055 SOT-23 on **B.Cu**, long axis north–south | KiCad stock SOT-23 pads |
| Pads | 1 VCC, 2 OUT, 3 GND (DRV5055 pinout) | |
| North | LED-window side (arrow on F.Fab) | |

Second source: on a NuPhy Air60 HE PCB (the same Gateron LP Magnetic Jade switches,
SOT-23 sensors on the bottom), calipers read 1.61 mm from the edge of a 5.2 mm centre hole
to the middle of the sensor, so the sensor centre is about 2.6 + 1.61 = 4.21 mm out,
directly south. That's within hand-measuring error of 4.30, so **4.30 mm is settled**; the
test-strip variants are now only a cross-check.

Variants for the test strip: `_S4.1` and `_S4.8` move the sensor 0.2 mm nearer or 0.5 mm
further out. 4.1 mm is the nearest possible: any closer and the pads come within 0.25 mm
of the 5.2 mm hole. The generator refuses to write anything tighter.

To change a dimension, edit `tools/gen_footprints.py` and rerun it:

```bash
python pcb/tools/gen_footprints.py
```

## First board: the sensor test strip

A small 2-layer board with three keys, one per sensor offset, plus a 5-pin header that
goes straight to the Pico rig from Part A. It's a minimal KiCad project that teaches the
whole flow (schematic → layout → fab files), costs a few dollars at JLCPCB, and
**replaces the perfboard jig**, since it puts the sensors exactly where a real PCB would.

**Status:** schematic and layout are done (ERC and DRC clean, schematic parity clean) on a
69.5 × 26.5 mm board. Steps 1–3 describe what's there, for reviewing or modifying it.

### 1. Create the project

1. Install KiCad (9 or newer) from kicad.org.
2. **File → New Project**, browse to `pcb/test-strip`, name it `test-strip`. **Untick** "Create a new folder for the project".
3. The `fp-lib-table` and `sym-lib-table` already in that folder add the `he-keyboard` libraries automatically.

### 2. Schematic

Open the schematic. Press **A** to place symbols:

| Ref | Symbol | Footprint (set with **F** / Footprint field) | Value |
|---|---|---|---|
| K1 | `he-keyboard:HE_Key` | `he-keyboard:Gateron_KS-33C_HE_S4.1` | S4.1 |
| K2 | `he-keyboard:HE_Key` | `he-keyboard:Gateron_KS-33C_HE` | S4.3 |
| K3 | `he-keyboard:HE_Key` | `he-keyboard:Gateron_KS-33C_HE_S4.8` | S4.8 |
| C1–C3 | `Device:C` | `Capacitor_SMD:C_0805_2012Metric` | 100nF |
| J1 | `Connector_Generic:Conn_01x05` | `Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical` | |

Wiring:
- Every key: VCC → `+3V3`, GND → `GND` (power symbols, press **P**).
- One 100 nF cap per key, between `+3V3` and `GND`, drawn next to that key.
- Key outputs to the header with net labels (**L**): K1 OUT → `OUT1`, K2 → `OUT2`, K3 → `OUT3`.
- J1: pin 1 `+3V3`, pin 2 `GND`, pins 3–5 `OUT1`–`OUT3`.
- Add a `PWR_FLAG` on `+3V3` and on `GND`, otherwise ERC complains that nothing drives them.

Then **Annotate** and run **ERC**, aiming for zero errors.

### 3. Layout

1. Open the PCB editor and run **Tools → Update PCB from Schematic** (F8).
2. Place K1, K2, K3 in a row at **18.00 mm pitch**: the tightest pitch under consideration, so it doubles as a crosstalk test. Type the positions in each footprint's properties (**E**), e.g. x = 100, 118, 136, y = 100.
3. Flip C1–C3 to the bottom (**F**) and put each within ~3 mm of its key's sensor pads.
4. Put J1 on the top side at one end of the board.
5. Draw the board outline on **Edge.Cuts**: a rectangle about 3 mm outside the switch courtyards.
6. Route the board: power with 0.4 mm tracks, signals with 0.25 mm. Add a GND fill zone on both layers.
7. Run **DRC**, then check it in the **3D viewer** (Alt+3): sensors on the bottom, under each switch's south side.

### 4. Order it

1. **File → Fabrication Outputs → Gerbers** plus **Drill Files**, then zip the output folder.
2. Upload to JLCPCB: 2 layers, 1.6 mm, any colour. Defaults are fine.
3. Order hand-soldering. The SOT-23 sensors and 0805 caps are easy with a fine tip.

### 5. Test

- Wire J1 to the Pico: pin 1 → 3V3 (36), pin 2 → AGND (33), OUT1–3 → GP26–28.
- Press the switches in (LED window north) and run `part-a/pico/main.py`.
- Compare rest-to-bottom-out span across the three offsets. 4.3 should be at least as good as
  the others; if it clearly isn't, revisit the footprint.

## Verified (KiCad 10.0.8)

- The footprints and symbol load and render cleanly with `kicad-cli`.
- The sensor pads match the stock `Package_TO_SOT_SMD:SOT-23` (mirrored for the bottom side), and the pinout matches KiCad's `DRV5055AxxDBZ` symbol: 1 VCC, 2 OUT, 3 GND.
