"""Write JLCPCB assembly files (BOM + CPL) for the left half's bottom side. Run with KiCad's bundled Python.

usage: python.exe jlc_assembly_files.py <board.kicad_pcb> <out dir>

Each Hall sensor is part of its key footprint (switch holes on top, SOT-23 pads on the bottom), so a
plain position export would put every sensor at its switch centre. Instead, a stock SOT-23 is fitted
to each key's three sensor pads on a scratch board, next to copies of the other bottom-side parts,
and kicad-cli exports positions from that, so rotations follow KiCad's usual bottom-side convention.
Check JLC's placement preview anyway: the single pin (3, GND) must sit on the single pad.
"""
import csv, math, pathlib, subprocess, sys, tempfile
import pcbnew

board_path, out_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
STOCK = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")
CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
# (comment, footprint name for JLC, LCSC part) per reference prefix / value
PARTS = {"sensor": ("DRV5055A3QDBZR", "SOT-23", "C266128"),
         "74HC4051": ("74HC4051PW,118", "TSSOP-16", "C5645"),
         "100nF": ("100nF", "0805", "C49678")}

src = pcbnew.LoadBoard(str(board_path))
scratch = pcbnew.BOARD()
P = lambda v: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))


def stock(lib, name):
    fp = pcbnew.FootprintLoad(str(STOCK / f"{lib}.pretty"), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


groups = {k: [] for k in PARTS}
for fp in src.GetFootprints():
    ref = fp.GetReference()
    if ref.startswith("K"):
        pads = {p.GetNumber(): P(p.GetPosition()) for p in fp.Pads() if p.GetNumber() in ("1", "2", "3")}
        # SOT-23 origin: midway between pin 3 and the midpoint of pins 1 and 2 (holds at any angle)
        m12 = ((pads["1"][0] + pads["2"][0]) / 2, (pads["1"][1] + pads["2"][1]) / 2)
        centre = ((m12[0] + pads["3"][0]) / 2, (m12[1] + pads["3"][1]) / 2)
        sot = stock("Package_TO_SOT_SMD", "SOT-23")
        scratch.Add(sot)
        sot.SetReference(ref)
        sot.Flip(sot.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        best = None
        for deg in range(360):                     # orientation whose pads land on this key's pads
            sot.SetOrientationDegrees(deg)
            sot.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(centre[0]), pcbnew.FromMM(centre[1])))
            err = sum(math.dist(P(p.GetPosition()), pads[p.GetNumber()]) for p in sot.Pads())
            if best is None or err < best[0]:
                best = (err, deg)
        if best[0] > 0.05:
            raise SystemExit(f"{ref}: no SOT-23 orientation fits the sensor pads (error {best[0]:.3f} mm)")
        sot.SetOrientationDegrees(best[1])
        groups["sensor"].append(ref)
    elif fp.IsFlipped() and fp.GetValue() in PARTS and not fp.IsDNP():
        lib, name = fp.GetFPIDAsString().split(":")
        dup = stock(lib, name)
        scratch.Add(dup)
        dup.SetReference(ref)
        dup.Flip(dup.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        dup.SetOrientationDegrees(fp.GetOrientationDegrees())
        dup.SetPosition(fp.GetPosition())
        groups[fp.GetValue()].append(ref)
    elif fp.IsFlipped():
        raise SystemExit(f"bottom-side {ref} ({fp.GetValue()}) has no LCSC part in PARTS")

out_dir.mkdir(parents=True, exist_ok=True)
stem = board_path.stem
order = lambda r: (r[0], int(r[1:]))
with open(out_dir / f"{stem}-bom-jlc.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for key, refs in groups.items():
        comment, footprint, lcsc = PARTS[key]
        w.writerow([comment, ",".join(sorted(refs, key=order)), footprint, lcsc])

with tempfile.TemporaryDirectory() as tmp:
    sb = pathlib.Path(tmp) / "jlc_scratch.kicad_pcb"
    pcbnew.SaveBoard(str(sb), scratch)
    pos = pathlib.Path(tmp) / "pos.csv"
    subprocess.run([CLI, "pcb", "export", "pos", "--side", "back", "--format", "csv", "--units", "mm",
                    "--output", str(pos), str(sb)], check=True, capture_output=True)
    rows = list(csv.DictReader(open(pos, encoding="utf-8")))
with open(out_dir / f"{stem}-cpl-jlc.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in sorted(rows, key=lambda r: order(r["Ref"])):
        w.writerow([r["Ref"], f'{float(r["PosX"]):.4f}mm', f'{float(r["PosY"]):.4f}mm', "Bottom", f'{float(r["Rot"]):.1f}'])
n = sum(len(v) for v in groups.values())
print(f"wrote {stem}-bom-jlc.csv and {stem}-cpl-jlc.csv: {n} parts "
      f"({len(groups['sensor'])} sensors, {len(groups['74HC4051'])} muxes, {len(groups['100nF'])} caps)")
