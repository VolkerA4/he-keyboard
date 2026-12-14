"""Place the left-half draft PCB (unrouted). Run with KiCad's bundled Python on a NEW board path.

usage: python.exe layout_left_half.py <project dir> <repo pcb/lib dir>
"""
import math, re, sys, pathlib
import pcbnew

proj = pathlib.Path(sys.argv[1])
userlib = pathlib.Path(sys.argv[2]) / "he-keyboard.pretty"
stock = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")
pcb_path = proj / "left-half.kicad_pcb"
sch = (proj / "left-half.kicad_sch").read_text(encoding="utf-8")
if pcb_path.exists():
    raise SystemExit("board already exists - this script only writes a fresh board")

mm = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
board = pcbnew.NewBoard(str(pcb_path))

# symbol uuid + footprint + field values per reference, straight from the schematic
SYM = {}
for m in re.finditer(r'\(symbol \(lib_id "([^"]+)"\).*?\(dnp (\w+)\) \(uuid ([0-9a-f-]+)\)(.*?)\(instances', sch, re.S):
    props = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', m.group(4)))
    if props["Reference"].startswith("#"):
        continue
    SYM[props["Reference"]] = dict(uuid=m.group(3), dnp=m.group(2) == "yes", **props)

# nets from the exported netlist
import xml.etree.ElementTree as ET
pad_net = {}
nets = {}
for net in ET.parse(proj / "net.xml").getroot().iter("net"):
    name = net.get("name")  # includes "unconnected-(...)" nets for no-connect pins, which pads must carry too
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni
    for node in net.iter("node"):
        pad_net[(node.get("ref"), node.get("pin"))] = ni

LIBDIR = {"he-keyboard": userlib}


def place(ref, x, y, rot=0, bottom=False):
    s = SYM[ref]
    lib, name = s["Footprint"].split(":")
    fp = pcbnew.FootprintLoad(str(LIBDIR.get(lib, stock / f"{lib}.pretty")), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(s["Value"])
    fp.GetField(pcbnew.FIELD_T_DESCRIPTION).SetText(s.get("Description", ""))
    fp.GetField(pcbnew.FIELD_T_DATASHEET).SetText(s.get("Datasheet", ""))
    for extra in ("MPN",):
        if extra in s:
            f = pcbnew.PCB_FIELD(fp, pcbnew.FIELD_T_USER, extra)
            f.SetText(s[extra]); f.SetVisible(False); f.SetLayer(pcbnew.F_Fab)
            fp.Add(f)
    fp.SetPath(pcbnew.KIID_PATH("/" + s["uuid"]))
    fp.SetSheetname("/")
    fp.SetSheetfile("left-half.kicad_sch")
    if s["dnp"]:
        fp.SetDNP(True)
    board.Add(fp)
    if bottom:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(P(x, y))
    for pad in fp.Pads():
        ni = pad_net.get((ref, pad.GetNumber()))
        if ni:
            pad.SetNet(ni)
    return fp


# ---- key geometry (Voyager, see pcb/PLAN-left-half.md) ----------------------
U = 19.05
OX, OY = 100.0, 100.0
# Columns pushed up, outer pinky -> inner index, measured from ZSA's printable Voyager template
# (QMK's layout data rounds these to 0, 0, 0.25, 0.5, 0.25, 0).
STAGGER = [0, 0, 0.24, 0.43, 0.08, -0.11]


def key_pos(c, r):
    return OX + c * U, OY + (r - STAGGER[c]) * U


# Thumb 1: ~0.1 u in from and ~1.2 u below the inner column's bottom key (template estimate);
# thumb 2: 1 u further along a 30 degree line.
_ix, _iy = key_pos(5, 3)
T1 = (_ix + 0.1 * U, _iy + 1.2 * U)
T2 = (T1[0] + U * math.cos(math.radians(30)), T1[1] + U * math.sin(math.radians(30)))
KEYPOS = [(*key_pos(c, r), 0) for c in range(6) for r in range(4)] + [(*T1, -30), (*T2, -30)]


def local(x, y, rot, dx, dy):
    """Key-local offset (dx east, dy south) -> board coords, for a footprint rotated rot deg (CCW)."""
    t = math.radians(rot)
    return x + dx * math.cos(t) + dy * math.sin(t), y - dx * math.sin(t) + dy * math.cos(t)


for k, (x, y, rot) in enumerate(KEYPOS):
    place(f"K{k + 1}", x, y, rot)
    cx, cy = local(x, y, rot, 3.5, 4.3)
    place(f"C{k + 1}", cx, cy, rot + 90, bottom=True)

# muxes on the bottom, in the free band between two rows of one column
MUX_KEY = {"U2": 5, "U3": 10, "U4": 18, "U5": 23}   # index into KEYPOS (K6, K11, K19, K24)
MUX_CAP = {"U2": "C27", "U3": "C29", "U4": "C31", "U5": "C33"}
for u, k in MUX_KEY.items():
    x, y, rot = KEYPOS[k]
    mx, my = local(x, y, rot, 0, -8.0)
    fpu = place(u, mx, my, rot, bottom=True)
    fpu.Reference().SetPosition(P(*local(x, y, rot, -5.4, -8.0)))
    fpu.Reference().SetTextAngleDegrees(rot + 90)
    cx, cy = local(x, y, rot, 5.6, -8.0)
    place(MUX_CAP[u], cx, cy, rot + 90, bottom=True)

# module, filter parts, strap, bulk cap, TRRS: inner edge, top side
MOD_X, MOD_Y = 214.0, 92.5   # high enough that the USB-C end lies on the board's top edge
place("U1", MOD_X, MOD_Y)
for i, (r, c) in enumerate([("R1", "C28"), ("R2", "C30"), ("R3", "C32"), ("R4", "C34")]):
    place(r, 206.5 + 4.5 * i, 109.0, 90)
    place(c, 206.5 + 4.5 * i, 114.0, 90)
place("R5", 206.5, 119.0, 90)
place("C35", 211.0, 119.0, 90)
# PJ320D: the plug nose is the footprint's -x end, so rotate 180 to face the east edge
place("J1", 218.0, 134.0, 180)

# Parts whose courtyard edge must BE the board edge (no margin on that side)
EDGE_FLUSH = {"U1": "top", "J1": "right"}

# ---- outline: convex hull of all courtyards + margin -------------------------
pts = []
M = 2.5
for fp in board.GetFootprints():
    side = EDGE_FLUSH.get(fp.GetReference())
    if side:  # axis-aligned parts: margin on every side except the flush one
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        l, t, r, b = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
        l, t, r, b = (l - (0 if side == "left" else M), t - (0 if side == "top" else M),
                      r + (0 if side == "right" else M), b + (0 if side == "bottom" else M))
        pts += [(l, t), (r, t), (r, b), (l, b)]
        continue
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        poly = fp.GetCourtyard(layer)
        for i in range(poly.OutlineCount()):
            ol = poly.Outline(i)
            for j in range(ol.PointCount()):
                p = ol.CPoint(j)
                for ex, ey in ((-M, -M), (M, -M), (M, M), (-M, M)):
                    pts.append((pcbnew.ToMM(p.x) + ex, pcbnew.ToMM(p.y) + ey))
pts = sorted(set((round(a, 3), round(b, 3)) for a, b in pts))


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


lower, upper = [], []
for p in pts:
    while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
        lower.pop()
    lower.append(p)
for p in reversed(pts):
    while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
        upper.pop()
    upper.append(p)
hull = lower[:-1] + upper[:-1]

for a, b in zip(hull, hull[1:] + hull[:1]):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)

for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets["GND"])
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    ol = z.Outline(); ol.NewOutline()
    for x, y in hull:
        ol.Append(mm(x), mm(y))
    board.Add(z)

t = pcbnew.PCB_TEXT(board)
t.SetText("HE split - left half - DRAFT (unrouted)")
t.SetPosition(P(OX + 2.2 * U, OY + 3.75 * U - 1))
t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True)
t.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5))); t.SetTextThickness(mm(0.22))
board.Add(t)

# Zones are left unfilled: ZONE_FILLER on a NewBoard() ignores holes and edges in 10.0.8.
# Fill afterwards with: kicad-cli pcb drc --refill-zones --save-board
pcbnew.SaveBoard(str(pcb_path), board)
xs, ys = [p[0] for p in hull], [p[1] for p in hull]
print(f"saved {pcb_path.name}: {len(board.GetFootprints())} footprints, outline {max(xs)-min(xs):.1f} x {max(ys)-min(ys):.1f} mm")
