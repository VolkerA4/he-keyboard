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
# centre, so the switch sits (THUMB2_CAP - 1) / 2 u further down the key's axis. THUMB2_NUDGE
# (mm along the thumb row, mm down the key's axis) is the extra offset that matches ZSA's 1:1
# printable, where thumb 2 sits slightly further out and lower than one plain key pitch.
THUMB2_CAP = 1.5
THUMB2_NUDGE = (1.5, 1.3)
_ix, _iy = key_pos(5, 3)
T1 = (_ix + 0.1 * U, _iy + 1.2 * U)
_t2 = (T1[0] + U * math.cos(math.radians(30)), T1[1] + U * math.sin(math.radians(30)))
T2 = local(*_t2, -30, THUMB2_NUDGE[0], (THUMB2_CAP - 1) / 2 * U + THUMB2_NUDGE[1])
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

# module, filter parts, strap, bulk cap, link socket and fuse: inner edge, top side
MOD_X, MOD_Y = 214.0, 92.5   # high enough that the USB-C end lies on the board's top edge
place("U1", MOD_X, MOD_Y)
for i, (r, c) in enumerate([("R1", "C28"), ("R2", "C30"), ("R3", "C32"), ("R4", "C34")]):
    place(r, 206.5 + 4.5 * i, 109.0, 90)
    place(c, 206.5 + 4.5 * i, 114.0, 90)
place("R5", 206.5, 119.0, 90)
place("C35", 211.0, 119.0, 90)
place("F1", 213.5, 132.0, 90)
# USB-C link socket J1: placed on the notch diagonal once the outline is known (below).
# LINK_FRONT is the mouth's distance from the footprint origin (the F.Fab body edge); the board
# edge goes there, so a plug's overmould clears the PCB.
LINK_FRONT = 3.65

# ---- mounting holes (M2, board-only: not in the schematic) --------------------
# Use brass standoffs and non-magnetic screws: steel near a sensor shifts its readings.
HOLES = [
    (OX + 0.5 * U, OY + 0.5 * U),                         # pinky columns line up: 4-key junctions
    (OX + 0.5 * U, OY + 2.5 * U),
    (OX + 4 * U, OY - 0.08 * U - U / 2 - 4.2),            # above column 5, under the top edge
    (OX + 3 * U, OY + (3 - 0.43) * U + U / 2 + 4.1),      # below column 4
    (OX + 4 * U, OY + (3 - 0.08) * U + U / 2 + 3.5),      # below column 5, above the bottom diagonal
    (216.5, 124.5),                                       # inner strip, between filter parts and link socket
]
for i, (x, y) in enumerate(HOLES):
    fp = pcbnew.FootprintLoad(str(stock / "MountingHole.pretty"), "MountingHole_2.2mm_M2")
    fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_2.2mm_M2"))
    fp.SetReference(f"H{i + 1}")
    fp.SetBoardOnly(True)
    fp.SetExcludedFromBOM(True)
    fp.SetExcludedFromPosFiles(True)
    board.Add(fp)
    fp.SetPosition(P(x, y))

# ---- outline: follows the keys -------------------------------------------------
# Union of every key's 19.05 mm cell (rotated for the thumbs), the module, the filter parts and
# the link socket; gaps narrower than 2 * CLOSE are filled and all corners rounded. The module's
# USB-C end and the link socket's mouth keep zero margin so they sit on the edge.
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
# one strip from under the module down to where the inner edge turns in, holding the filter parts:
# the inner edge sits INNER_GAP past the module, and turns in at NOTCH_Y
INNER_GAP, NOTCH_Y = 2.5, 140.8
x_inner = r + INNER_GAP
rc = [bbox_mm(fpref[ref]) for ref in ("R1", "R2", "R3", "R4", "R5", "C28", "C30", "C32", "C34", "C35", "F1")]
outline.BooleanAdd(rect(min(v[0] for v in rc) - M, b, x_inner, NOTCH_Y))

# ---- edge fills: straighten the outline into a Voyager-like silhouette --------
def cell_corners(i):
    """The 4 corners of key i's keycap cell, as a dict of its west/east/north/south-most points."""
    x, y, rot = KEYPOS[i]
    hw, hl = U / 2, CAP_LEN[i] * U / 2
    pts_ = [local(x, y, rot, dx, dy) for dx, dy in ((-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl))]
    return dict(W=min(pts_), E=max(pts_), N=min(pts_, key=lambda p: p[1]), S=max(pts_, key=lambda p: p[1]))


T1c, T2c = cell_corners(24), cell_corners(25)
h = U / 2
y_top = bbox_mm(fpref["U1"])[1]          # USB-C end of the module
y_low = OY + 3 * U + h                   # bottom of the pinky columns
# Every diagonal edge uses the thumb arm's angle, so the outline reads as one family of lines
DIAG_ANGLE = 30.0
NOTCH_ANGLE = ARM_ANGLE = DIAG_ANGLE
tan = lambda a: math.tan(math.radians(a))
# top: flat across the outer pinky column, then up at DIAG_ANGLE from the boundary between
# columns 1 and 2 (TOP_DIAG_START, in u from column 1's centre) to the USB-C level, then across
TOP_DIAG_START = 0.5
y0 = OY - h
xd = OX + TOP_DIAG_START * U
outline.BooleanAdd(poly([(OX - h, y0), (xd, y0), (xd + (y0 - y_top) / tan(DIAG_ANGLE), y_top),
                         (x_inner, y_top), (x_inner, OY + U), (OX - h, OY + U)]))
# inner side: straight down to NOTCH_Y, in at NOTCH_ANGLE to a vertical in line with thumb 2's
# north corner, down to that corner (thumb 2's own upper edge then runs out to its east corner)
y_j = NOTCH_Y
x_v = T2c["N"][0]
outline.BooleanAdd(poly([(OX + 5 * U, OY), (x_inner, OY), (x_inner, y_j),
                         (x_v, y_j + (x_inner - x_v) * tan(NOTCH_ANGLE)), T2c["N"], T1c["N"],
                         (OX + 5 * U, T1c["N"][1])]))

# link socket: centred on that diagonal, mouth flush with it and square to it, so the cable
# leaves at NOTCH_ANGLE below horizontal. Rotating by NOTCH_ANGLE turns the mouth (+y) to face out.
na, nb = (x_inner, y_j), (x_v, y_j + (x_inner - x_v) * tan(NOTCH_ANGLE))
if math.dist(na, nb) < 15:
    raise SystemExit(f"notch diagonal only {math.dist(na, nb):.1f} mm - too short for the link socket")
s_, c_ = math.sin(math.radians(NOTCH_ANGLE)), math.cos(math.radians(NOTCH_ANGLE))
J1_POS = ((na[0] + nb[0]) / 2 - LINK_FRONT * s_, (na[1] + nb[1]) / 2 - LINK_FRONT * c_)
j1 = place("J1", *J1_POS, NOTCH_ANGLE)
j1.Reference().SetPosition(P(*J1_POS))   # onto the body, clear of the LINK label behind it

# The plug works either way up only if A6/B6 (D+) and A7/B7 (D-) are tied, but those pads
# interleave at 0.5 mm pitch, which Freerouting can't untangle at 30 degrees. So pre-route the
# ties as locked copper (in socket-local mm, +y towards the mouth): D- loops behind the pads on
# F.Cu; D+ drops to B.Cu through one via per pad, outside that loop.
def link_net(pad):
    return next(p.GetNet() for p in j1.Pads() if p.GetNumber() == pad)


def link_track(pts, pad, layer=pcbnew.F_Cu, w=0.15):
    for a, b_ in zip(pts, pts[1:]):
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(P(*local(*J1_POS, NOTCH_ANGLE, *a))); tr.SetEnd(P(*local(*J1_POS, NOTCH_ANGLE, *b_)))
        tr.SetWidth(mm(w)); tr.SetLayer(layer); tr.SetNet(link_net(pad)); tr.SetLocked(True)
        board.Add(tr)


def link_via(pt, pad):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(*local(*J1_POS, NOTCH_ANGLE, *pt)))
    v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(link_net(pad)); v.SetLocked(True)
    board.Add(v)


PY = -4.045   # pad row
link_track([(-0.75, PY), (-0.75, -5.0), (-1.15, -5.4), (-1.15, -6.6), (0.45, -6.6), (0.45, -5.05),
            (0.25, -4.85), (0.25, PY)], "A7")                                   # D-: B7 round to A7
link_track([(-0.25, PY), (-0.25, -5.55)], "A6")                                 # D+: A6 to its via
link_track([(0.75, PY), (0.75, -4.9), (1.3, -5.45), (1.3, -5.7)], "B6")         # D+: B6 to its via
link_via((-0.25, -5.55), "A6")
link_via((1.3, -5.7), "B6")
link_track([(-0.25, -5.55), (1.3, -5.7)], "A6", layer=pcbnew.B_Cu)              # D+ tie underneath
for g in j1.GraphicalItems():   # the stock silk runs to the courtyard, past the mouth: trim it
    if g.GetLayer() == pcbnew.F_SilkS and g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        for get, put in ((g.GetStart, g.SetStart), (g.GetEnd, g.SetEnd)):
            dx, dy = pcbnew.ToMM(get().x) - J1_POS[0], pcbnew.ToMM(get().y) - J1_POS[1]
            lx, ly = dx * c_ - dy * s_, dx * s_ + dy * c_   # board -> footprint-local
            put(P(*local(*J1_POS, NOTCH_ANGLE, lx, min(ly, LINK_FRONT - 0.3))))
# bottom: flat at the pinky-column bottom to column 3's bottom-right corner, then down parallel to
# the thumb arm (ARM_ANGLE) until directly above thumb 1's west corner, then straight down to it
x_b = OX + 3 * U + h
outline.BooleanAdd(poly([(OX + U + h, OY + 3 * U), (OX + U + h, y_low), (x_b, y_low),
                         (T1c["W"][0], y_low + (T1c["W"][0] - x_b) * tan(ARM_ANGLE)), T1c["W"], T1c["N"],
                         (OX + 5 * U, OY + 3 * U)]))
# between the thumbs: vertical from thumb 1's bottom edge down to thumb 2's west corner
_sw, _se = T1c["W"], T1c["S"]
_y_on_t1 = _sw[1] + (T2c["W"][0] - _sw[0]) * (_se[1] - _sw[1]) / (_se[0] - _sw[0])
outline.BooleanAdd(poly([(T2c["W"][0], _y_on_t1), T1c["S"], T1c["E"], T2c["W"]]))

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

ADD_ZONES = "--no-zones" not in sys.argv  # route without pours, then add them (route_left_half.py)
for layer in ((pcbnew.F_Cu, pcbnew.B_Cu) if ADD_ZONES else ()):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets["GND"])
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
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

# mark the link socket so it isn't mistaken for the module's USB port
t = pcbnew.PCB_TEXT(board)
t.SetText("LINK")
t.SetPosition(P(*local(*J1_POS, NOTCH_ANGLE, 0, -6.6)))   # just behind the socket, parallel to it
t.SetTextAngleDegrees(NOTCH_ANGLE)
t.SetLayer(pcbnew.F_SilkS)
t.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2))); t.SetTextThickness(mm(0.18))
board.Add(t)

# Zones are left unfilled: ZONE_FILLER on a NewBoard() ignores holes and edges in 10.0.8.
# Fill afterwards with: kicad-cli pcb drc --refill-zones --save-board
pcbnew.SaveBoard(str(pcb_path), board)
xs, ys = [p[0] for p in edge_pts], [p[1] for p in edge_pts]
print(f"saved {pcb_path.name}: {len(board.GetFootprints())} footprints, outline {max(xs)-min(xs):.1f} x {max(ys)-min(ys):.1f} mm")
