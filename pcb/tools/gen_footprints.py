"""Generate KiCad footprints for the Gateron LP Magnetic Jade (KS-33C) with its Hall sensor.

One footprint = one key: the switch's mounting holes on the top, plus a DRV5055 (SOT-23)
land pattern on the BOTTOM copper, offset south of the switch centre where the
magnet sits. Pad numbers match the DRV5055 pinout: 1 VCC, 2 OUT, 3 GND.

Dimensions are from Gateron SPEC-KS-33C-003 rev 2:
  - 2x Ø1.70 locating pegs, 10.15 apart (page 4/7)
  - Ø5.20 centre hole for the housing boss (page 4/7)
  - sensor centre 4.30 ± 0.05 south of the switch centre (page 4)

    python gen_footprints.py            # writes ../lib/he-keyboard.pretty/
"""

import pathlib
import uuid

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "lib" / "he-keyboard.pretty"

PEG_X = 10.15 / 2
PEG_D = 1.70
BOSS_D = 5.20
HOUSING = 14.0       # base of the housing / plate cutout
HOUSING_TOP = 14.6   # widest part of the cover

# KiCad stock SOT-23 land pattern (Package_TO_SOT_SMD:SOT-23), long axis north-south.
# Mirrored in X because it sits on the bottom side and we draw it as seen from the top.
SOT_ROW_X = 0.9375
SOT_PITCH = 0.95
SOT_PAD = (1.475, 0.6)
SOT_BODY = (1.3, 2.9)  # x, y

MIN_HOLE_CLEARANCE = 0.25  # copper to non-plated hole edge, mm (comfortable for JLCPCB)

# (footprint name, sensor offset south in mm, description suffix)
VARIANTS = [
    ("Gateron_KS-33C_HE", 4.30, "sensor at the spec position, 4.30 mm south"),
    # 4.1 is as near as the sensor can go while keeping MIN_HOLE_CLEARANCE from the boss hole
    ("Gateron_KS-33C_HE_S4.1", 4.10, "TEST VARIANT: sensor 4.10 mm south (0.2 mm nearer centre)"),
    ("Gateron_KS-33C_HE_S4.8", 4.80, "TEST VARIANT: sensor 4.80 mm south (0.5 mm further out)"),
]


def uid(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "he-keyboard/" + "/".join(map(str, parts))))


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


def text_effects(size=1.0, thick=0.15, mirror=False):
    j = " (justify mirror)" if mirror else ""
    return f"(effects (font (size {f(size)} {f(size)}) (thickness {f(thick)})){j})"


def line(name, layer, x1, y1, x2, y2, width):
    return (f'\t(fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
            f'(stroke (width {f(width)}) (type solid)) (layer "{layer}") (uuid "{uid(name, layer, x1, y1, x2, y2)}"))')


def rect(name, layer, x1, y1, x2, y2, width):
    return (f'\t(fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
            f'(stroke (width {f(width)}) (type solid)) (fill none) (layer "{layer}") (uuid "{uid(name, layer, "rect", x1, y1)}"))')


def footprint(name, sy, note):
    out = [
        f'(footprint "{name}"',
        "\t(version 20240108)",
        '\t(generator "he-keyboard-gen")',
        '\t(generator_version "1.0")',
        '\t(layer "F.Cu")',
        f'\t(descr "Gateron LP Magnetic Jade KS-33C key with DRV5055 Hall sensor (SOT-23) on the bottom side; {note}")',
        '\t(tags "keyboard hall effect magnetic switch low profile gateron KS-33C DRV5055")',
        f'\t(property "Reference" "K1" (at 0 -8.4 0) (layer "F.SilkS") (uuid "{uid(name, "ref")}") {text_effects()})',
        f'\t(property "Value" "{name}" (at 0 8.6 0) (layer "F.Fab") (uuid "{uid(name, "val")}") {text_effects(0.8, 0.12)})',
        f'\t(property "Footprint" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "fp")}") {text_effects()})',
        f'\t(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "ds")}") {text_effects()})',
        f'\t(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "desc")}") {text_effects()})',
        "\t(attr smd)",
    ]

    # Switch outlines (fab = real size, courtyard = cover plus margin)
    h, ht = HOUSING / 2, HOUSING_TOP / 2
    out.append(rect(name, "F.Fab", -h, -h, h, h, 0.1))
    out.append(rect(name, "Dwgs.User", -ht, -ht, ht, ht, 0.1))
    out.append(rect(name, "F.CrtYd", -ht - 0.25, -ht - 0.25, ht + 0.25, ht + 0.25, 0.05))
    # North marker on the fab layer (LED-window side of the switch)
    out.append(line(name, "F.Fab", -0.8, -h + 1.6, 0, -h + 0.6, 0.1))
    out.append(line(name, "F.Fab", 0, -h + 0.6, 0.8, -h + 1.6, 0.1))

    # Sensor body, silkscreen pin-1 mark and courtyard on the bottom
    bx, by = SOT_BODY[0] / 2, SOT_BODY[1] / 2
    out.append(rect(name, "B.Fab", -bx, sy - by, bx, sy + by, 0.1))
    cx = SOT_ROW_X + SOT_PAD[0] / 2 + 0.25
    cy = SOT_PITCH + SOT_PAD[1] / 2 + 0.25
    out.append(rect(name, "B.CrtYd", -cx, sy - cy, cx, sy + cy, 0.05))
    # pin 1 is north-east as seen from the top (north-west when you look at the bottom)
    p1x = SOT_ROW_X + SOT_PAD[0] / 2 + 0.15
    out.append(line(name, "B.SilkS", p1x, sy - SOT_PITCH - 0.3, p1x, sy - SOT_PITCH + 0.3, 0.12))
    out.append(f'\t(fp_text user "HE" (at 0 {f(sy + 2.1)} 0) (layer "B.SilkS") (uuid "{uid(name, "he")}") {text_effects(0.8, 0.12, mirror=True)})')

    # Mechanical holes
    for i, x in enumerate((-PEG_X, PEG_X)):
        out.append(f'\t(pad "" np_thru_hole circle (at {f(x)} 0) (size {f(PEG_D)} {f(PEG_D)}) (drill {f(PEG_D)}) '
                   f'(layers "*.Cu" "*.Mask") (uuid "{uid(name, "peg", i)}"))')
    out.append(f'\t(pad "" np_thru_hole circle (at 0 0) (size {f(BOSS_D)} {f(BOSS_D)}) (drill {f(BOSS_D)}) '
               f'(layers "*.Cu" "*.Mask") (uuid "{uid(name, "boss")}"))')

    # DRV5055 land pattern on B.Cu: 1 VCC, 2 OUT, 3 GND
    pads = [("1", SOT_ROW_X, sy - SOT_PITCH), ("2", SOT_ROW_X, sy + SOT_PITCH), ("3", -SOT_ROW_X, sy)]
    for num, x, y in pads:
        out.append(f'\t(pad "{num}" smd roundrect (at {f(x)} {f(y)}) (size {f(SOT_PAD[0])} {f(SOT_PAD[1])}) '
                   f'(layers "B.Cu" "B.Paste" "B.Mask") (roundrect_rratio 0.25) (uuid "{uid(name, "pad", num)}"))')

    out.append(")")
    return "\n".join(out) + "\n"


def boss_clearance(sy):
    """Distance from the nearest sensor pad corner to the edge of the boss hole."""
    near_y = sy - SOT_PITCH - SOT_PAD[1] / 2
    near_x = SOT_ROW_X - SOT_PAD[0] / 2
    return (near_x ** 2 + near_y ** 2) ** 0.5 - BOSS_D / 2


# Waveshare RP2040-Zero (dimension drawing on the Waveshare wiki): 18.00 x 23.50 mm, USB-C on the
# north short edge, castellated pins at 2.54 mm. Long edges: 9 pins, first 1.59 mm from the USB
# edge. South edge: 5 pins, outer ones 3.92 mm from the sides. Numbered as Waveshare does:
# 1-9 = GP0-GP8 down the east edge, 10-14 = GP9-GP13 east->west along the south edge,
# 15-23 = GP14, GP15, GP26, GP27, GP28, GP29, 3V3, GND, 5V up the west edge.
MOD_W, MOD_H = 18.0, 23.5


def module_footprint():
    name = "RP2040-Zero"
    hw, hh = MOD_W / 2, MOD_H / 2
    out = [
        f'(footprint "{name}"',
        "\t(version 20240108)",
        '\t(generator "he-keyboard-gen")',
        '\t(generator_version "1.0")',
        '\t(layer "F.Cu")',
        '\t(descr "Waveshare RP2040-Zero, castellated, soldered flat on the top side. USB-C on the north edge. '
        'Bottom-side test pads (GP17-GP25) are not broken out: keep exposed copper out from under the module.")',
        '\t(tags "RP2040 Zero Waveshare castellated module")',
        f'\t(property "Reference" "U1" (at 0 {f(-hh - 1.5)} 0) (layer "F.SilkS") (uuid "{uid(name, "ref")}") {text_effects()})',
        f'\t(property "Value" "{name}" (at 0 0 0) (layer "F.Fab") (uuid "{uid(name, "val")}") {text_effects()})',
        f'\t(property "Footprint" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "fp")}") {text_effects()})',
        f'\t(property "Datasheet" "https://www.waveshare.com/wiki/RP2040-Zero" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "ds")}") {text_effects()})',
        f'\t(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "desc")}") {text_effects()})',
        "\t(attr smd)",
        rect(name, "F.Fab", -hw, -hh, hw, hh, 0.1),
        rect(name, "F.CrtYd", -hw - 1.25, -hh - 0.25, hw + 1.25, hh + 1.25, 0.05),
        f'\t(fp_text user "USB-C" (at 0 {f(-hh + 2.5)} 0) (layer "F.Fab") (uuid "{uid(name, "usb")}") {text_effects(1.0, 0.15)})',
        line(name, "F.SilkS", -hw - 1.2, -hh, -hw - 1.2, -hh + 0.8, 0.12),  # pin-23 corner mark
    ]
    pads = []
    ys = [-hh + 1.59 + 2.54 * k for k in range(9)]
    for k, y in enumerate(ys):
        pads.append((str(1 + k), hw, y, (2.0, 1.2)))            # east edge, GP0-GP8 north->south
        pads.append((str(23 - k), -hw, y, (2.0, 1.2)))          # west edge, 5V..GP14 north->south
    for k in range(5):
        pads.append((str(10 + k), hw - 3.92 - 2.54 * k, hh, (1.2, 2.0)))  # south edge, GP9-GP13 east->west
    for num, x, y, (w, h) in pads:
        out.append(f'\t(pad "{num}" smd roundrect (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) '
                   f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.2) (uuid "{uid(name, "pad", num)}"))')
    out.append(")")
    return name, "\n".join(out) + "\n"


def main():
    for name, sy, _ in VARIANTS:
        gap = boss_clearance(sy)
        if gap < MIN_HOLE_CLEARANCE:
            raise SystemExit(f"{name}: sensor pads only {gap:.2f} mm from the boss hole (need {MIN_HOLE_CLEARANCE})")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stale in OUT_DIR.glob("Gateron_KS-33C_HE*.kicad_mod"):
        stale.unlink()
    for name, sy, note in VARIANTS:
        path = OUT_DIR / f"{name}.kicad_mod"
        path.write_text(footprint(name, sy, note), newline="\n")
        print(f"wrote {path.relative_to(OUT_DIR.parent.parent)}  (pad-to-hole {boss_clearance(sy):.2f} mm)")

    name, text = module_footprint()
    path = OUT_DIR / f"{name}.kicad_mod"
    path.write_text(text, newline="\n")
    print(f"wrote {path.relative_to(OUT_DIR.parent.parent)}")


if __name__ == "__main__":
    main()
