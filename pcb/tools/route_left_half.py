"""Freerouting round trip for the left-half board. Run with KiCad's bundled Python.

    python.exe route_left_half.py export <board.kicad_pcb> <out.dsn>
    freerouting-cli -de <out.dsn> -do <routes.ses> -mp 100
    python.exe route_left_half.py import <board.kicad_pcb> <routes.ses>

The board should be generated with `layout_left_half.py --no-zones`: with GND pours present,
Freerouting treats GND as already connected and can leave islands. `import` brings the routes
back and adds GND pours on both layers, following the board outline. Fill them afterwards with
`kicad-cli pcb drc --refill-zones --save-board`.
"""
import sys
import pcbnew

cmd, pcb_path, other = sys.argv[1:4]
board = pcbnew.LoadBoard(pcb_path)

if cmd == "export":
    if len(board.Zones()):
        raise SystemExit("board has zones - regenerate it with layout_left_half.py --no-zones")
    if not pcbnew.ExportSpecctraDSN(board, other):
        raise SystemExit("DSN export failed")
    print("exported", other)

elif cmd == "import":
    if not pcbnew.ImportSpecctraSES(board, other):
        raise SystemExit("SES import failed")
    outline = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(outline, False) or outline.OutlineCount() != 1:
        raise SystemExit("could not read a single closed board outline")
    gnd = board.FindNet("GND")
    ol = outline.Outline(0)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)  # small SMD pads: solid, no thermal spokes
        zo = z.Outline()
        zo.NewOutline()
        for i in range(ol.PointCount()):
            zo.Append(ol.CPoint(i).x, ol.CPoint(i).y)
        board.Add(z)
    pcbnew.SaveBoard(pcb_path, board)
    tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    length = sum(pcbnew.ToMM(t.GetLength()) for t in tracks)
    print(f"imported {other}: {len(tracks)} track segments ({length:.0f} mm), {len(vias)} vias; GND pours added")

    # Freerouting necks tracks down to squeeze into the TSSOP mux pins. GND stubs thinner than
    # the fab minimum are redundant with the solid pour connection: drop them. Done on the file
    # text, since deleting items through the SWIG bindings is unreliable in 10.0.8.
    import re
    MIN_GND = 0.15
    text = open(pcb_path, encoding="utf-8").read()
    seg = re.compile(r'\t\(segment\n(?:\t\t.*\n)*?\t\)\n')
    dropped = 0

    def keep(m):
        global dropped
        w = float(re.search(r'\(width ([\d.]+)\)', m.group(0)).group(1))
        if '(net "GND")' in m.group(0) and w < MIN_GND:
            dropped += 1
            return ""
        return m.group(0)

    text = seg.sub(keep, text)
    open(pcb_path, "w", encoding="utf-8", newline="\n").write(text)
    print(f"dropped {dropped} GND stub(s) narrower than {MIN_GND} mm")

else:
    raise SystemExit(f"unknown command {cmd!r}")
