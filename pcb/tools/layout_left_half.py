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
fpref = {}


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
    fpref[ref] = fp
    return fp


# ---- key geometry (Voyager, see pcb/PLAN-left-half.md) ----------------------
U = 19.05
OX, OY = 100.0, 100.0
# Columns pushed up, outer pinky -> inner index, measured from ZSA's printable Voyager template
# (QMK's layout data rounds these to 0, 0, 0.25, 0.5, 0.25, 0).
STAGGER = [0, 0, 0.24, 0.43, 0.08, -0.11]


def key_pos(c, r):
    return OX + c * U, OY + (r - STAGGER[c]) * U


def local(x, y, rot, dx, dy):
    """Key-local offset (dx east, dy south) -> board coords, for a footprint rotated rot deg (CCW)."""
    t = math.radians(rot)
    return x + dx * math.cos(t) + dy * math.sin(t), y - dx * math.sin(t) + dy * math.cos(t)


# Thumb 1: ~0.1 u in from and ~1.2 u below the inner column's bottom key (template estimate).
# Thumb 2: 1 u further along a 30 degree line, but its keycap is longer (THUMB2_CAP u along the
# key's own north-south axis, top edge where a 1u cap's would be) with the switch at the cap's
# centre, so the switch sits (THUMB2_CAP - 1) / 2 u further down the key's axis.
THUMB2_CAP = 1.5
_ix, _iy = key_pos(5, 3)
T1 = (_ix + 0.1 * U, _iy + 1.2 * U)
_t2 = (T1[0] + U * math.cos(math.radians(30)), T1[1] + U * math.sin(math.radians(30)))
T2 = local(*_t2, -30, 0, (THUMB2_CAP - 1) / 2 * U)
KEYPOS = [(*key_pos(c, r), 0) for c in range(6) for r in range(4)] + [(*T1, -30), (*T2, -30)]
CAP_LEN = [1.0] * 25 + [THUMB2_CAP]   # keycap length in u (north-south), for the outline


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

# ---- outline: follows the keys -------------------------------------------------
# Union of every key's 19.05 mm cell (rotated for the thumbs), the module, the filter parts and
# the jack; gaps narrower than 2 * CLOSE are filled and all corners rounded. The module's USB-C
# end and the jack's plug nose keep zero margin so they sit on the edge.
CLOSE, ROUND, M = 3.0, 1.0, 1.5
ERR = mm(0.01)


def poly(points):
    sp = pcbnew.SHAPE_POLY_SET()
    sp.NewOutline()
    for x, y in points:
        sp.Append(mm(x), mm(y))
    return sp


def bbox_mm(fp):
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    return [pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]


def rect(l, t, r, b):
    return poly([(l, t), (r, t), (r, b), (l, b)])


outline = pcbnew.SHAPE_POLY_SET()
for (x, y, rot), cap in zip(KEYPOS, CAP_LEN):
    hw, hl = U / 2, cap * U / 2
    outline.BooleanAdd(poly([local(x, y, rot, dx, dy) for dx, dy in ((-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl))]))

l, t, r, b = bbox_mm(fpref["U1"])
outline.BooleanAdd(rect(l - M, t, r + M, b + M))              # USB-C end flush with the top edge
# one strip from under the module down past the jack, holding the filter parts; the jack's
# plug nose sets (and sits flush with) its inner edge
jl, jt, jr, jb = bbox_mm(fpref["J1"])
rc = [bbox_mm(fpref[ref]) for ref in ("R1", "R2", "R3", "R4", "R5", "C28", "C30", "C32", "C34", "C35")]
outline.BooleanAdd(rect(min([v[0] for v in rc] + [jl]) - M, b, jr, jb + M))

outline.Inflate(mm(CLOSE), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)   # close gaps, round inside corners
outline.Inflate(-mm(CLOSE), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)
outline.Inflate(-mm(ROUND), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)  # round outside corners
outline.Inflate(mm(ROUND), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)
outline.Simplify()
if outline.OutlineCount() != 1:
    raise SystemExit(f"outline has {outline.OutlineCount()} separate pieces - widen CLOSE")

ol = outline.Outline(0)
edge_pts = []
for i in range(ol.PointCount()):  # drop near-duplicate points: KiCad rejects sub-micron segments
    q = (pcbnew.ToMM(ol.CPoint(i).x), pcbnew.ToMM(ol.CPoint(i).y))
    if not edge_pts or math.dist(q, edge_pts[-1]) >= 0.02:
        edge_pts.append(q)
while math.dist(edge_pts[0], edge_pts[-1]) < 0.02:
    edge_pts.pop()
for a, b in zip(edge_pts, edge_pts[1:] + edge_pts[:1]):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)

for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets["GND"])
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    zo = z.Outline(); zo.NewOutline()
    for x, y in edge_pts:
        zo.Append(mm(x), mm(y))
    board.Add(z)

# draft label on the back, behind the module where nothing else is
t = pcbnew.PCB_TEXT(board)
t.SetText("HE split L - DRAFT")
t.SetPosition(P(MOD_X, MOD_Y))
t.SetTextAngleDegrees(90)
t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True)
t.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5))); t.SetTextThickness(mm(0.22))
board.Add(t)

# Zones are left unfilled: ZONE_FILLER on a NewBoard() ignores holes and edges in 10.0.8.
# Fill afterwards with: kicad-cli pcb drc --refill-zones --save-board
pcbnew.SaveBoard(str(pcb_path), board)
xs, ys = [p[0] for p in edge_pts], [p[1] for p in edge_pts]
print(f"saved {pcb_path.name}: {len(board.GetFootprints())} footprints, outline {max(xs)-min(xs):.1f} x {max(ys)-min(ys):.1f} mm")
