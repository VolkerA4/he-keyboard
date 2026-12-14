"""Write a 1:1 printable PDF of the layout for a paper mock-up (gate 3). Run with KiCad's bundled Python.

usage: python.exe print_layout.py <board.kicad_pcb> <out.pdf>

Page 1 is the left half, page 2 the right half (mirrored). Each shows the board outline, a keycap
outline per key (CAP mm square, 1.5u long for K26), switch centres, the module, the link socket
and the mounting holes, plus a 50 mm square to check the print scale. US Letter, print at 100%.
"""
import math, sys
import pcbnew

board_path, out_path = sys.argv[1:3]
board = pcbnew.LoadBoard(board_path)
CAP, U = 18.3, 19.05
PAGE_W, PAGE_H = 612, 792            # US Letter, pt
PT = 72 / 25.4                       # pt per mm

to_mm = pcbnew.ToMM
outline = pcbnew.SHAPE_POLY_SET()
board.GetBoardPolygonOutlines(outline, False)
ol = outline.Outline(0)
edge = [(to_mm(ol.CPoint(i).x), to_mm(ol.CPoint(i).y)) for i in range(ol.PointCount())]
x0, x1 = min(p[0] for p in edge), max(p[0] for p in edge)
y0, y1 = min(p[1] for p in edge), max(p[1] for p in edge)


def key_rect(fp):
    x, y = to_mm(fp.GetPosition().x), to_mm(fp.GetPosition().y)
    r = math.radians(fp.GetOrientationDegrees())
    hw = CAP / 2
    hl = (1.5 * U - (U - CAP)) / 2 if fp.GetReference() == "K26" else CAP / 2
    loc = lambda dx, dy: (x + dx * math.cos(r) + dy * math.sin(r), y - dx * math.sin(r) + dy * math.cos(r))
    return [loc(dx, dy) for dx, dy in ((-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl))]


def courtyard(fp):
    poly = fp.GetCourtyard(pcbnew.F_CrtYd)
    o = poly.Outline(0)
    return [(to_mm(o.CPoint(i).x), to_mm(o.CPoint(i).y)) for i in range(o.PointCount())]


keys, parts, holes = [], [], []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    pos = (to_mm(fp.GetPosition().x), to_mm(fp.GetPosition().y))
    if ref.startswith("K"):
        keys.append((ref, pos, key_rect(fp)))
    elif ref in ("U1", "J1"):
        parts.append(({"U1": "RP2040-Zero", "J1": "LINK"}[ref], pos, courtyard(fp)))
    elif ref.startswith("H"):
        holes.append(pos)


def page(mirror):
    ox = (PAGE_W / PT - (x1 - x0)) / 2          # centre the board horizontally, 25 mm from the top
    oy = 25.0
    def P(p):
        x = (x0 + x1 - p[0]) if mirror else p[0]
        return (ox + x - x0) * PT, PAGE_H - (oy + p[1] - y0) * PT

    ops = []
    def poly(pts, width=0.5, gray=0.0, dash=False):
        ops.append(f"{gray} G {width} w {'[3 2] 0 d' if dash else '[] 0 d'}")
        a = [P(p) for p in pts]
        ops.append(f"{a[0][0]:.2f} {a[0][1]:.2f} m " + " ".join(f"{x:.2f} {y:.2f} l" for x, y in a[1:]) + " h S")

    def circle(c, r, width=0.4, gray=0.0):
        cx, cy = P(c); r *= PT; k = 0.5523 * r
        ops.append(f"{gray} G {width} w [] 0 d {cx + r:.2f} {cy:.2f} m "
                   f"{cx + r:.2f} {cy + k:.2f} {cx + k:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c "
                   f"{cx - k:.2f} {cy + r:.2f} {cx - r:.2f} {cy + k:.2f} {cx - r:.2f} {cy:.2f} c "
                   f"{cx - r:.2f} {cy - k:.2f} {cx - k:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c "
                   f"{cx + k:.2f} {cy - r:.2f} {cx + r:.2f} {cy - k:.2f} {cx + r:.2f} {cy:.2f} c S")

    def text(x, y, s, size=7, gray=0.0):      # x, y in pt
        s = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        ops.append(f"BT /F1 {size} Tf {gray} g {x:.2f} {y:.2f} Td ({s}) Tj ET")

    poly(edge, width=0.8)
    for name, pos, pts in parts:
        poly(pts, width=0.4, gray=0.5, dash=True)
        cx, cy = P(pos)
        text(cx - len(name) * 1.6, cy - 2, name, size=5.5, gray=0.4)
    for h in holes:
        circle(h, 1.1, gray=0.4)
    for ref, pos, pts in keys:
        poly(pts, width=0.6)
        cx, cy = P(pos)
        ops.append(f"0 G 0.3 w [] 0 d {cx - 4:.2f} {cy:.2f} m {cx + 4:.2f} {cy:.2f} l S {cx:.2f} {cy - 4:.2f} m {cx:.2f} {cy + 4:.2f} l S")
        text(cx + 3, cy + 3, ref, size=6, gray=0.35)

    # scale check and notes, below the board
    by = PAGE_H - (oy + (y1 - y0) + 15) * PT
    sq = 50 * PT
    ops.append(f"0 G 0.5 w [] 0 d {36:.2f} {by - sq:.2f} {sq:.2f} {sq:.2f} re S")
    text(36 + sq + 10, by - 14, "Print at 100% / Actual size (no 'fit to page').", size=9)
    text(36 + sq + 10, by - 28, "The square on the left must measure 50.0 mm.", size=9)
    text(36 + sq + 10, by - 48, f"Keycap outlines: {CAP} mm (K26: 1.5u). Crosses: switch centres.", size=8, gray=0.3)
    text(36 + sq + 10, by - 60, "Dashed: module and link socket footprints. Circles: M2 holes.", size=8, gray=0.3)
    title = "HE split - RIGHT half (mirror of left), 1:1" if mirror else "HE split - left half, 1:1"
    text(36, PAGE_H - 40, title, size=12)
    return "\n".join(ops)


# minimal PDF writer: one Helvetica font, one content stream per page
streams = [page(False), page(True)]
objs = ["<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [" + " ".join(f"{4 + 2 * i} 0 R" for i in range(len(streams))) + f"] /Count {len(streams)} >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
for i, s in enumerate(streams):
    objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>")
    objs.append(f"<< /Length {len(s.encode('latin-1'))} >>\nstream\n{s}\nendstream")
out, offsets = b"%PDF-1.4\n", []
for n, o in enumerate(objs, 1):
    offsets.append(len(out))
    out += f"{n} 0 obj\n{o}\nendobj\n".encode("latin-1")
xref = len(out)
out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
open(out_path, "wb").write(out)
print(f"wrote {out_path}: board {x1 - x0:.1f} x {y1 - y0:.1f} mm, {len(keys)} keys, 2 pages")
