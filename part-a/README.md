# Part A: Hall sensor test rig

Goal: measure real sensor output vs. travel for the Gateron LP Magnetic Jade (KS-33C)
before designing any PCB. Answers four questions:

1. **Which DRV5055 variant?** A3 (15 mV/mT) vs A2 (30 mV/mT): which gives the most counts without clipping.
2. ~~**Is the sensor position right?**~~ Settled: 4.30 mm south of switch centre, on the PCB underside. Gateron's spec drawing (page 4) and a NuPhy Air60 HE PCB (~4.2 mm by calipers) agree.
3. **How noisy is it?** Sets how fine your actuation-point steps can be.
4. **Crosstalk:** does pressing a neighbour move this key's reading at 18.00 vs 19.05 mm pitch?

## Files

| File | What it is |
|---|---|
| `pico/main.py` | MicroPython firmware for the Pico: reads sensors, answers serial commands |
| `host/log_sweep.py` | PC script: logs a travel sweep to CSV and plots it |
| `jig/drill_template.svg` | 1:1 printable drill template: 3 switch positions (W at 18.00, DUT, E at 19.05) |
| `jig/depth_gauges.scad` | OpenSCAD: 3D-printable caps that press the stem to known depths |

## Parts

Ordering for the whole left half is in [`../left-half/BOM.md`](../left-half/BOM.md); this
is just what the rig uses.

- Raspberry Pi Pico H (plain, non-W, so the low-noise SMPS trick works) and a micro-USB data cable
- DRV5055**A3**QDBZR ×5, plus DRV5055**A2**QDBZR ×3 and DRV5055**A4**QDBZR ×2 for comparison (SOT-23)
- SOT-23 breakout boards, or solder fine wires straight to the parts
- 0.1 µF ceramic caps, one per sensor, right at the sensor between VCC and GND
- 3× Gateron LP Magnetic Jade
- Perfboard, or a scrap 1.6 mm FR4 blank, roughly 70 × 40 mm
- Drills: 0.8, 1.7 and 5.2 mm (5.2 mm is close to 13/64″)
- Optional: 74HC4051 in DIP-16, for mux tests and the firmware port
- Optional: 3D printer access for the depth gauges

## Wiring

DRV5055 DBZ (SOT-23) pinout: **1 = VCC, 2 = OUT, 3 = GND**. Confirm this against the datasheet before soldering.

| Sensor | VCC | GND | OUT → Pico |
|---|---|---|---|
| W   | 3V3(OUT), pin 36 | AGND, pin 33 | GP26 / ADC0, pin 31 |
| DUT | 3V3(OUT), pin 36 | AGND, pin 33 | GP27 / ADC1, pin 32 |
| E   | 3V3(OUT), pin 36 | AGND, pin 33 | GP28 / ADC2, pin 34 |

Power the sensors from the Pico's 3V3 so they share the ADC's reference. The sensor
is ratiometric, so supply drift then cancels out.

Mux mode (optional): 74HC4051 S0–S2 → GP6–GP8 (the keyboard's pin map), COM → GP26,
/E → GND, VEE → GND, VCC → 3V3. In `main.py`, set `USE_MUX = True`,
`MUX_SELECT_PINS = (6, 7, 8)`, and change each sensor's source to its mux channel (0–7).

## Building the jig

1. Print `drill_template.svg` at **100% / actual size**. Measure the 50 mm scale bar.
2. Tape the template to the board and centre-punch every mark.
3. Drill the pegs at 1.7 mm, the centre at 5.2 mm, and the red sensor pilots at 0.8 mm.
4. Mark **N** on the top side. When you flip the board, the pilot holes show where each sensor goes underneath.
5. Glue each sensor on the **underside**, centred on its pilot hole. The branded face points down, away from the board, so the back of the package touches the board.
6. Push the switches into the top side, LED window to the north. Pegs in their holes, boss through the 5.2 mm hole. A dot of hot glue on a corner holds each switch.

Before gluing, check the template's sensor position against a real switch's magnet
window on its underside. I read the position off the spec drawing, so it's approximate.

## Firmware

1. Flash MicroPython onto the Pico: hold BOOTSEL, plug in, and drag the UF2 from micropython.org.
2. Copy `pico/main.py` to the Pico, for example with Thonny. It runs on boot.
3. Open the serial port (Thonny shell, PuTTY at any baud) and type `h`.

| Command | Does |
|---|---|
| `s [n]` | mean / std / min / max over n samples (default 2000) |
| `p [secs]` | peak capture: press each key to bottom-out a few times during the window |
| `w` | live readings at 20 Hz; send any line to stop |
| `r` | scan-rate check (MicroPython is slow; this is a lower bound, not the real-firmware rate) |

Output lines are CSV with a tag (`STATS,DUT,mean,std,min,max,mT`), so you can paste them into a spreadsheet.

## Tests

**1. Rest and bottom-out (every variant).** Run `p`, then bottom out each key a few times.
Record min (rest), max (bottom), and span for each sensor.
- Good: the span is large (A3: expect roughly 900–1100 counts if the field matches Gateron's spec).
- Clipping: max reading sits near 4095 (or min near 0). Use a less sensitive variant (A3 → A4).
- Small span (a few hundred counts): use a more sensitive variant (A3 → A2).
- Output goes **down** when pressed: the field polarity is reversed. This doesn't break anything, since the sensor is bipolar.

**2. Travel sweep.** On the PC:

```bash
pip install pyserial matplotlib
```

```bash
python host/log_sweep.py COM5 --out sweep_a3.csv
```

Enter `0` with the switch at rest. Then seat each depth gauge on the DUT and enter its
**measured** depth. Expect a smooth, monotonic curve. Hall output vs. distance is
non-linear, steeper near the bottom, and firmware calibration handles that.

**3. Noise.** Use `s 5000` at rest and again with a gauge seated mid-travel.
The std in counts, divided by the counts/mm slope at that depth, gives your noise
in mm. Under 0.02 mm makes 0.1 mm actuation steps and rapid trigger comfortable.

**4. Crosstalk.** Run `w` and press only W, then only E, while watching the DUT column.
Note how many counts the DUT moves, as a percentage of its own span, at each pitch.

**5. Sensor offset sanity check (optional).** On a spare board, glue a sensor 1 mm off
the drawn position and repeat test 1. This shows how sensitive the span is to
placement error, which tells you how carefully the PCB footprint must be drawn.

## Bring back for Part B

- Variant chosen, plus rest/bottom counts and span for each sensor
- The sweep CSVs
- Noise std at rest and mid-travel
- Crosstalk counts at 18.00 and 19.05 mm
- The measured stem protrusion and the switch's real stack-up (does the housing sit on the board, or need a plate?)
