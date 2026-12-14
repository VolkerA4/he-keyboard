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
                                   │ GP14 serial, 5 V ── USB-C link socket ── right half
                                   │ GP15 handedness strap
                                   └ USB-C (on module) ── PC
```

### Why these choices

| Decision | Choice | Reason |
|---|---|---|
| MCU | Waveshare RP2040-Zero module | No USB, crystal or flash circuit to design; Boardloaf-HE uses it |
| Mux | **4 × 74HC4051**, select lines shared | Same scheme as the Boardloaf-HE firmware (3 muxes on GP26–28, select GP6–8). We add a 4th mux on GP29, so the port is mostly config: 4 rows × 7 columns instead of 3 × 6 |
| Sensor | DRV5055A3 (final variant from the test strip) | ±85 mT range at 3.3 V |
| Split link | Second USB-C socket used as a plain cable (not USB): serial on D+ (GP14), spare serial on D− (GP13), 5 V on VBUS, handedness on GP15 | Serial pins match the Boardloaf-HE `keyboard.json`. Any USB 2.0 C-to-C data cable works; safer to plug than TRRS, whose contacts short while sliding in. 5 V (not 3.3 V) is shared so each half's own regulator powers only its half |
| Layers | 2-layer, GND pour both sides | Enough for 26 analog lines. Fall back to 4-layer (cheap at JLC) if routing gets cramped |
| Assembly | All SMD parts on the **bottom** (sensors, muxes, caps); module and link socket hand-soldered | One-sided JLC assembly is cheapest; 26 SOT-23s by hand is tedious |

This replaces the 2 × CD74HC4067 idea in `left-half/BOM.md`: the 4067 would need a 4th
select line and a different matrix layout in firmware.

### Draft pin map (RP2040-Zero)

| Pin | Use |
|---|---|
| GP26, GP27, GP28, GP29 | ADC ← mux U1–U4 COM |
| GP6, GP7, GP8 | Mux S0, S1, S2 (all four muxes) |
| GP14 | Split serial (link D+) |
| GP13 | Spare second serial wire (link D−), for full duplex later |
| GP15 | Handedness: strap to GND on the left PCB, 3V3 on the right |
| 3V3 / GND | Sensors, muxes |
| 5V | Link VBUS, through a 500 mA polyfuse (F1) |

Mux enable (/E) tied to GND. Unused mux channel 7 on each mux tied to GND, so a stray read
returns a known value.

**Confirmed:** the RP2040-Zero brings GP29 (ADC3) out on the west edge, so all four ADC inputs
are available. GP16 drives the module's onboard WS2812 LED; avoid it.

### Analog details

- 100 nF at every sensor (as on the test strip), 100 nF per mux, 10 µF bulk near the module.
- Footprints for an optional RC filter at each ADC pin (series 0 Ω fitted, 1 nF to GND not fitted), so filtering can be added without a respin.
- Power: the DRV5055 draws 2 mA typical, 4 mA max at 3.3 V (TI datasheet), so 26 sensors take ~52 mA (max ~104 mA). With the RP2040, flash and LED, each half needs roughly 85 mA typical, ~195 mA worst case, from its module's own 3.3 V regulator (RT9013-33 on Waveshare's schematic). Only 5 V crosses the link, so one regulator never powers both halves. Keep the sensors on the module's 3.3 V: the DRV5055 is ratiometric and the RP2040's ADC reference is that same rail (200 Ω + 2.2 µF filter), so supply drift cancels; a separate sensor regulator would break that. Confirm ICC on the test strip, and cap the LED brightness in firmware.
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
| Column stagger, outer pinky → inner index (upward) | **Used: 0, 0, +0.24, +0.43, +0.08, −0.11 u**, measured from ZSA's printable template. (QMK's layout data rounds these to 0, 0, +0.25, +0.5, +0.25, 0.) | Chosen as the better source. Template measurements are good to about ±1 mm; the pinky and ring columns agree with QMK, and the middle and index columns differ by 1–3 mm |
| Thumb keys | Thumb 1: ~0.1 u in from and ~1.2 u below the inner column's bottom key. Thumb 2: 1 u further along a **~30°** line, with a **1.5u keycap** (switch at the cap's centre, so 0.25 u further down the key's own axis) | Angle well supported: the bottom plate's thumb-arm edge runs at 30.7°, and a review says 30°. The 1.5u cap's long side is assumed to run along the key's north–south axis (`THUMB2_CAP` in the layout script). Positions approximate |

Sources: `keyboards/zsa/voyager/keyboard.json` in qmk/qmk_firmware, the ZSA Voyager 1:1 PDF,
the danieldk.eu and benfrain.com reviews, and the bottom-plate STL from ZSA's printables page
(`voyager_stl.zip`). ZSA hasn't published PCB files. The STL zip contains only the left and
right bottom plates: they confirm the pitch and the thumb angle, but have no switch cut-outs,
so the middle/index stagger comes from the template measurement. Check it on a real Voyager (or a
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
- `split`: USB-C link socket and polyfuse

## Draft KiCad project (`pcb/left-half/`)

A generated board: full schematic (ERC clean), every part placed, and autorouted with
Freerouting. DRC is clean: 0 errors, 0 unconnected pads, schematic parity OK (one expected
warning: the link socket's trimmed silkscreen differs from the library footprint).

| Part | Placement |
|---|---|
| K1–K24 | 6 columns × 4 rows at 19.05 mm, stagger from ZSA's printable template |
| K25, K26 | Thumb keys on a 30° line; K26 centred on a 1.5u keycap, nudged 1.5 mm out along the line and 1.3 mm down (`THUMB2_NUDGE`) to match ZSA's 1:1 printable. Overlaid on that printable, all 26 key centres agree within 0.3 mm |
| C1–C26 | Bottom, next to each sensor |
| U2–U5 (74HC4051) | Bottom, in the free band between two rows: under K6, K11, K19, K24 |
| U1 (RP2040-Zero) | Top, inner top corner, USB-C end on the top edge |
| R1–R4, C28–C34 (DNP), R5, C35 | Top, below the module |
| J1 (USB-C link) | Top, centred on the inner notch's 30° diagonal, mouth flush with it, so the cable plugs in at an angle. Marked LINK on the silkscreen |
| F1 (polyfuse) | Top, below the filter parts |
| H1–H6 (M2 holes) | Two at the pinky-column junctions, one under the top edge, two near the bottom, one in the inner strip. Board-only (not in the schematic) |

Routing: Freerouting CLI v2.6.0 (`freerouting-cli-2.6.0-windows-x64.zip` from the official GitHub
release, SHA-256 checked; kept outside the repo). The board is routed without GND pours, so GND
gets real traces, then the pours are added with solid pad connections. 93 vias, about 3.5 m of
track. The link socket's D+/D− ties (its interleaved A6/B6 and A7/B7 pads) are pre-routed and
locked by the layout script, since Freerouting can't untangle them with the socket at 30°. The
export step hands Freerouting an outline inset by 0.4 mm, since it otherwise ignores KiCad's
0.5 mm copper-to-edge rule. Rules: 0.2 mm tracks and 0.15 mm clearance, with a 0.13 mm minimum
where tracks neck into the mux pins (JLCPCB's minimum is 0.127 mm). Freerouting necks a few GND
stubs below that; the import step widens them to 0.13 mm rather than dropping them, because the
pour can't always reach a pad between fine-pitch pins.

Regenerate it (only into a fresh folder: the layout script refuses to touch an existing board):

```bash
python pcb/tools/gen_left_half_sch.py . "C:/Program Files/KiCad/10.0/share/kicad/symbols" pcb/left-half/left-half.kicad_sch <root uuid from the existing .kicad_sch>
kicad-cli sch export netlist --format kicadxml --output pcb/left-half/net.xml pcb/left-half/left-half.kicad_sch
"C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/layout_left_half.py pcb/left-half pcb/lib --no-zones
"C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/route_left_half.py export pcb/left-half/left-half.kicad_pcb left-half.dsn
freerouting-cli -de left-half.dsn -do left-half.ses -mp 100
"C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/route_left_half.py import pcb/left-half/left-half.kicad_pcb left-half.ses
kicad-cli pcb drc --refill-zones --save-board --schematic-parity pcb/left-half/left-half.kicad_pcb
# JLC assembly files (bottom side): BOM and CPL into the fab folder
"C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/jlc_assembly_files.py pcb/left-half/left-half.kicad_pcb pcb/left-half/fab
```

Known gaps in the draft:
- **Routing is automatic**: complete and DRC-clean, but not hand-tidied. On the top layer, one strip of GND pour enclosed by parallel tracks is dropped as an unconnected island (harmless).
- The outline is a Voyager-like silhouette: the union of each key's cell (19.05 mm, or 1.5u long for K26), the module, and a strip for the filter parts and link socket, plus straightening fills drawn from the outline sketches:
  - **Top:** flat across the outer pinky column, then a diagonal up from the boundary between columns 1 and 2 (`TOP_DIAG_START`) to USB-C level, then straight across.
  - **Inner side:** 2.5 mm past the module (`INNER_GAP`) down to `NOTCH_Y`, then a diagonal in to a vertical in line with thumb 2's top corner, then along thumb 2's upper edge.
  - **Bottom:** flat at the pinky-column bottom to column 3's bottom-right corner, then a diagonal down until directly above thumb 1's outer corner, then straight down to it.
  - **Between the thumbs:** a vertical step.
  Every diagonal runs at the thumb arm's angle (`DIAG_ANGLE` = 30° in the layout script), so all edges are horizontal, vertical, 30° or square to 30°. All corners are rounded. Compare it with the Voyager bottom-plate shape when designing the case.
- The module's USB-C end and the link socket's mouth both sit on the board edge. The socket is the HRO TYPE-C-31-M-12 (16-pin, hand-soldered on the top side), centred on the notch diagonal and rotated by the same 30° so its mouth (the footprint's +y end) faces square out of that edge. Its stock silkscreen runs past the mouth, so the layout script trims it, which makes DRC note that the footprint differs from the library copy.
- **Link safety:** use only one USB cable, into either half's module. CC is left open, so a PC plugged into a LINK socket by mistake never powers it; but a linked half pushes 5 V onto a PC port if the link cable goes to the PC. The polyfuse limits a short while plugging.
- **Stagger** uses the template measurements (about ±1 mm). To change it, edit `STAGGER` in `pcb/tools/layout_left_half.py` and regenerate; the thumbs follow the inner column.
- **Under the module**: the RP2040-Zero has exposed test pads on its underside. Keep the carrier's top layer under it to solder mask only (no exposed copper or vias).

## Parked for later (can be done before the test strip arrives)

- [x] Confirm the RP2040-Zero exposes GP29 on a usable pad (gate 4): yes, GP29/ADC3 is the 4th pin on the west edge (Waveshare pinout)
- [ ] Port the Boardloaf-HE / TrueStrike42 QMK fork to a 4 × 7 mux config on a Pico with a 74HC4051 on a breadboard (gate 2)

## Gates before ordering the left-half PCB

| # | Gate | Answers |
|---|---|---|
| 1 | Test strip built and measured | Sensor offset cross-check (4.3 settled from the spec drawing plus a NuPhy measurement), polarity, noise, crosstalk at 18 mm, sensor current, whether a plate is needed and at what height |
| 2 | Firmware running on the test strip | Port the Boardloaf-HE / TrueStrike42 QMK fork to a 4 × 7 mux config on a Pico with one 74HC4051 on a breadboard. Proves the pin map before the PCB exists |
| 3 | Keycaps in hand, plus a 1:1 paper print of the layout | ~~Keycaps clear each other~~ Done: NuPhy caps are 18.3 mm, leaving at least 0.75 mm between any two caps (thumb K25 to K24: 1.21 mm; K25 to K26: 2.25 mm). Still to do: the stagger and thumb positions feel right under your hand, using `docs/print/layout-1to1.pdf` (`pcb/tools/print_layout.py`) |
| 4 | ~~RP2040-Zero GP29 confirmed~~ Done: GP29 is on an edge pin | Final mux count: 4 × 74HC4051 |
| 5 | ~~Parts at LCSC~~ Done (2026-12-14) | DRV5055A3QDBZR C266128 (Extended, 127 in stock: recheck before ordering), 74HC4051PW,118 C5645 (Extended), 100 nF 0805 C49678 (Basic). See `left-half/BOM.md` |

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
