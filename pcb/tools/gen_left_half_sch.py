"""Generate the left-half schematic (draft). All connections by labels / power symbols at pin ends.

usage: python gen_left_half_sch.py <repo> <kicad symbols dir> <out .kicad_sch> <root uuid>
"""
import sys, re, uuid, pathlib

repo, symdir, out = map(pathlib.Path, sys.argv[1:4])
ROOT = sys.argv[4]
PROJECT = "left-half"


def uid(*k):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "he-keyboard/left-half/" + "/".join(map(str, k))))


def block(text, name):
    i = text.index(f'(symbol "{name}"')
    d = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            d += 1
        elif text[j] == ")":
            d -= 1
            if d == 0:
                return text[i:j + 1]


LIBS = {
    "he-keyboard": repo / "pcb/lib/he-keyboard.kicad_sym",
    "Device": symdir / "Device.kicad_sym",
    "74xx": symdir / "74xx.kicad_sym",
    "Connector": symdir / "Connector.kicad_sym",
    "power": symdir / "power.kicad_sym",
}
USED = ["he-keyboard:HE_Key", "he-keyboard:RP2040_Zero", "Device:C", "Device:R", "74xx:74HC4051",
        "Device:Polyfuse", "Connector:USB_C_Receptacle_USB2.0_16P", "power:+3V3", "power:+5V", "power:GND",
        "power:PWR_FLAG"]
libsyms, PINS = [], {}
for lid in USED:
    lib, name = lid.split(":")
    b = block(LIBS[lib].read_text(encoding="utf-8"), name)
    libsyms.append(b.replace(f'(symbol "{name}"', f'(symbol "{lid}"', 1))
    PINS[lid] = {m.group(4): (float(m.group(1)), float(m.group(2)), int(float(m.group(3))))
                 for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\).*?\(number "([^"]+)"', b, re.S)}

items = []


def n(v):
    return f"{round(v, 4):g}"


def eff(justify=None, hide=False):
    x = (f" (justify {justify})" if justify else "") + (" (hide yes)" if hide else "")
    return f"(effects (font (size 1.27 1.27)){x})"


def pin_end(lid, X, Y, num):
    px, py, ang = PINS[lid][num]
    return X + px, Y - py, ang


LABEL_FOR_PIN = {0: (180, "right bottom"), 180: (0, "left bottom"), 270: (90, "left bottom"), 90: (270, "right bottom")}


def label(text, x, y, pin_ang):
    a, j = LABEL_FOR_PIN[pin_ang]
    items.append(f'\t(label "{text}" (at {n(x)} {n(y)} {a}) (effects (font (size 1.27 1.27)) (justify {j})) (uuid {uid("l", text, x, y)}))')


def no_connect(x, y):
    items.append(f"\t(no_connect (at {n(x)} {n(y)}) (uuid {uid('nc', x, y)}))")


def wire(x1, y1, x2, y2):
    items.append(f"\t(wire (pts (xy {n(x1)} {n(y1)}) (xy {n(x2)} {n(y2)})) (stroke (width 0) (type default)) (uuid {uid('w', x1, y1, x2, y2)}))")


def symbol(lid, ref, value, X, Y, props, dnp=False):
    lines = [f'\t(symbol (lib_id "{lid}") (at {n(X)} {n(Y)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid {uid("s", ref)})']
    for name, val, dx, dy, just, hide in props:
        lines.append(f'\t\t(property "{name}" "{val}" (at {n(X + dx)} {n(Y + dy)} 0) {eff(just, hide)})')
    for p in PINS[lid]:
        lines.append(f'\t\t(pin "{p}" (uuid {uid("p", ref, p)}))')
    lines.append(f'\t\t(instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1))))')
    lines.append("\t)")
    items.append("\n".join(lines))


pwr_n = [0]


def power(kind, x, y):
    if kind == "PWR_FLAG":
        ref, vy = "#FLG01", -3.81
    else:
        pwr_n[0] += 1
        ref, vy = f"#PWR{pwr_n[0]:03d}", (-3.556 if kind in ("+3V3", "+5V") else 3.81)
    symbol(f"power:{kind}", ref, kind, x, y, [("Reference", ref, 0, 0, None, True), ("Value", kind, 0, vy, None, False),
                                               ("Footprint", "", 0, 0, None, True), ("Datasheet", "", 0, 0, None, True),
                                               ("Description", "", 0, 0, None, True)])


def std_props(ref, value, fp, desc="", rx=3.81, ry=-1.27, vx=3.81, vy=1.27, ds=""):
    return [("Reference", ref, rx, ry, "left", False), ("Value", value, vx, vy, "left", False),
            ("Footprint", fp, 0, 0, None, True), ("Datasheet", ds, 0, 0, None, True), ("Description", desc, 0, 0, None, True)]


def cap(ref, value, X, Y, top_net="+3V3", dnp=False):
    symbol("Device:C", ref, value, X, Y, std_props(ref, value, "Capacitor_SMD:C_0805_2012Metric", "Unpolarized capacitor"), dnp)
    x1, y1, _ = pin_end("Device:C", X, Y, "1")
    x2, y2, _ = pin_end("Device:C", X, Y, "2")
    if top_net == "+3V3":
        power("+3V3", x1, y1)
    else:
        label(top_net, x1, y1, 270)
    power("GND", x2, y2)


# ---- keys -----------------------------------------------------------------
# K1-K24: columns outer pinky -> inner index, rows top -> bottom; K25/K26: thumbs.
KEYS = [(c, r) for c in range(6) for r in range(4)] + [("T", 1), ("T", 2)]
# mux assignment: (mux index, channel) for each key, grouped by board region
MUX_OF = {}
groups = [list(range(0, 7)), list(range(7, 14)), list(range(14, 20)), list(range(20, 26))]
for m, g in enumerate(groups):
    for ch, k in enumerate(g):
        MUX_OF[k] = (m, ch)

cnum = 0
for k, (c, r) in enumerate(KEYS):
    ref = f"K{k + 1}"
    where = f"thumb {r}" if c == "T" else f"col {c + 1} row {r + 1}"
    X = 33.02 + (k % 7) * 33.02 + 12.7
    Y = 38.1 + (k // 7) * 33.02
    symbol("he-keyboard:HE_Key", ref, where, X, Y, [
        ("Reference", ref, 6.35, -6.35, "left", False), ("Value", where, 6.35, 6.35, "left", False),
        ("Footprint", "he-keyboard:Gateron_KS-33C_HE", 0, 0, None, True),
        ("Datasheet", "https://www.ti.com/lit/ds/symlink/drv5055.pdf", 0, 0, None, True),
        ("Description", "Gateron LP Magnetic Jade key with DRV5055 Hall sensor", 0, 0, None, True),
        ("MPN", "DRV5055A3QDBZR", 0, 0, None, True)])
    vx, vy, _ = pin_end("he-keyboard:HE_Key", X, Y, "1")
    ox, oy, oa = pin_end("he-keyboard:HE_Key", X, Y, "2")
    gx, gy, _ = pin_end("he-keyboard:HE_Key", X, Y, "3")
    power("+3V3", vx, vy)
    power("GND", gx, gy)
    label(f"KEY{k + 1}", ox, oy, oa)
    cnum += 1
    cap(f"C{cnum}", "100nF", X - 12.7, Y)

# ---- muxes ----------------------------------------------------------------
CH_PIN = {0: "13", 1: "14", 2: "15", 3: "12", 4: "1", 5: "5", 6: "2", 7: "4"}
MUX = "74xx:74HC4051"
for m in range(4):
    ref = f"U{m + 2}"
    X, Y = 290.83, 45.72 + m * 50.8
    symbol(MUX, ref, "74HC4051", X, Y, std_props(ref, "74HC4051", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
                                                 f"Analog mux {m}: keys -> ADC{m}", rx=2.54, ry=-13.97, vx=2.54, vy=16.51))
    used = {ch: k for k, (mm, ch) in MUX_OF.items() if mm == m}
    for ch in range(8):
        x, y, a = pin_end(MUX, X, Y, CH_PIN[ch])
        if ch in used:
            label(f"KEY{used[ch] + 1}", x, y, a)
        else:
            power("GND", x, y)  # unused channel: known value if ever selected
    for pinnum, net in (("11", "SEL0"), ("10", "SEL1"), ("9", "SEL2"), ("3", f"MUX{m}")):
        x, y, a = pin_end(MUX, X, Y, pinnum)
        label(net, x, y, a)
    x, y, _ = pin_end(MUX, X, Y, "6")   # ~E: always enabled
    power("GND", x, y)
    vx_, vy_, _ = pin_end(MUX, X, Y, "7")   # VEE joins GND with a wire, one GND symbol
    gx_, gy_, _ = pin_end(MUX, X, Y, "8")
    wire(vx_, vy_, gx_, gy_)
    power("GND", gx_, gy_)
    x, y, _ = pin_end(MUX, X, Y, "16")
    power("+3V3", x, y)
    cnum += 1
    cap(f"C{cnum}", "100nF", X + 20.32, Y)
    # optional RC filter between mux and ADC: series R fitted (0R), shunt C not fitted
    rref = f"R{m + 1}"
    RX = X + 35.56
    symbol("Device:R", rref, "0R", RX, Y, std_props(rref, "0R", "Resistor_SMD:R_0805_2012Metric", "ADC series resistor (filter option)"))
    x, y, a = pin_end("Device:R", RX, Y, "1"); label(f"MUX{m}", x, y, a)
    x, y, a = pin_end("Device:R", RX, Y, "2"); label(f"ADC{m}", x, y, a)
    cnum += 1
    cap(f"C{cnum}", "1nF", RX + 10.16, Y, top_net=f"ADC{m}", dnp=True)

# ---- MCU module -------------------------------------------------------------
MOD = "he-keyboard:RP2040_Zero"
MX, MY = 393.7, 76.2
symbol(MOD, "U1", "RP2040_Zero", MX, MY, std_props("U1", "RP2040_Zero", "he-keyboard:RP2040-Zero",
                                                   "Waveshare RP2040-Zero", rx=-10.16, ry=-21.59, vx=-10.16, vy=21.59,
                                                   ds="https://www.waveshare.com/wiki/RP2040-Zero"))
GP_NET = {"7": "SEL0", "8": "SEL1", "9": "SEL2", "14": "SPLIT_AUX", "15": "SPLIT", "16": "HAND",
          "17": "ADC0", "18": "ADC1", "19": "ADC2", "20": "ADC3"}
for num, (px, py, ang) in PINS[MOD].items():
    x, y = MX + px, MY - py
    if num in GP_NET:
        label(GP_NET[num], x, y, ang)
    elif num == "21":
        power("+3V3", x, y)
    elif num == "23":
        power("+5V", x, y)   # module 5V pin = its USB VBUS; shared with the other half over the link
    elif num == "22":
        power("GND", x, y)
        wire(x, y, x + 10.16, y)
        power("PWR_FLAG", x + 10.16, y)
    else:
        no_connect(x, y)  # unused GPIOs

# handedness strap (left half: GP15 pulled low)
symbol("Device:R", "R5", "10k", 365.76, 139.7, std_props("R5", "10k", "Resistor_SMD:R_0805_2012Metric", "Handedness strap: to GND on the left PCB, to 3V3 on the right"))
x, y, a = pin_end("Device:R", 365.76, 139.7, "1"); label("HAND", x, y, a)
x, y, _ = pin_end("Device:R", 365.76, 139.7, "2"); power("GND", x, y)

# bulk decoupling
cnum += 1
cap(f"C{cnum}", "10uF", 381.0, 139.7)

# ---- split link -----------------------------------------------------------
# A second USB-C socket used as a plain cable, not USB: any USB 2.0 C-to-C data cable joins the
# halves. A6/B6 and A7/B7 are tied so the plug works either way up. CC is left open, so a PC or
# charger plugged in here by mistake never supplies power. VBUS carries 5 V from whichever half is
# on USB, through a polyfuse so a short while plugging can't take down the host port.
USBC = "Connector:USB_C_Receptacle_USB2.0_16P"
JX, JY = 355.6, 185.42
symbol(USBC, "J1", "LINK", JX, JY, std_props("J1", "LINK", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
                                            "Split link (not USB): D+ serial, D- spare serial, VBUS 5 V, CC open",
                                            rx=-15.24, ry=-24.13, vx=-15.24, vy=27.94))
for num, net in (("A6", "SPLIT"), ("B6", "SPLIT"), ("A7", "SPLIT_AUX"), ("B7", "SPLIT_AUX"), ("A4", "VLINK")):
    x, y, a = pin_end(USBC, JX, JY, num)   # VBUS pins are stacked: one label joins all four
    label(net, x, y, a)
for num in ("A5", "B5", "A8", "B8"):
    no_connect(*pin_end(USBC, JX, JY, num)[:2])
power("GND", *pin_end(USBC, JX, JY, "A1")[:2])   # stacked GND pins
power("GND", *pin_end(USBC, JX, JY, "SH")[:2])
FX, FY = 381.0, 177.8
symbol("Device:Polyfuse", "F1", "500mA", FX, FY, std_props("F1", "500mA", "Fuse:Fuse_1206_3216Metric",
                                                           "Resettable fuse on the link's 5 V, 500 mA hold"))
x, y, a = pin_end("Device:Polyfuse", FX, FY, "1"); power("+5V", x, y)
x, y, a = pin_end("Device:Polyfuse", FX, FY, "2"); label("VLINK", x, y, a)

doc = ["(kicad_sch", "\t(version 20260306)", '\t(generator "eeschema")', '\t(generator_version "10.0")',
       f"\t(uuid {ROOT})", '\t(paper "A3")',
       '\t(title_block (title "HE split keyboard - left half (DRAFT)") (comment 1 "26 keys, 4 x 74HC4051 -> RP2040-Zero GP26-29, USB-C split link") (comment 2 "Generated draft: verify before fab"))',
       "\t(lib_symbols", *("\t\t" + s.replace("\n", "\n\t\t") for s in libsyms), "\t)",
       *items, '\t(sheet_instances (path "/" (page "1")))', "\t(embedded_fonts no)", ")"]
out.write_text("\n".join(doc) + "\n", newline="\n")
print("wrote", out, "-", cnum, "caps")
