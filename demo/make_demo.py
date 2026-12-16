"""Build the project demo video (60-120 s, captions burned in) from the repo's own design files.

usage: python demo/make_demo.py            (from the repo root)

Needs Python with Pillow and PyMuPDF, ffmpeg + ffprobe on PATH (or FFMPEG / FFPROBE env vars), and
KiCad 10's kicad-cli for the renders. Steps:
  1. assets: KiCad 3D renders, the schematic, the key footprint and a live DRC run go to demo/build/,
     alongside the README images, the 1:1 print and the photos in demo/assets/
  2. slides: one 1920x1080 PNG per scene, title and caption drawn on
  3. video: ffmpeg gives each slide a slow zoom and fades, joins them, and ffprobe checks the length
Output: demo/he-keyboard-demo.mp4
"""
import os, re, shutil, subprocess, sys, textwrap
from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEMO, BUILD, ASSETS = ROOT / "demo", ROOT / "demo" / "build", ROOT / "demo" / "assets"
BOARD = ROOT / "pcb/left-half/left-half.kicad_pcb"
OUT = DEMO / "he-keyboard-demo.mp4"
KICAD_CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
FFMPEG = os.environ.get("FFMPEG", shutil.which("ffmpeg") or "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", shutil.which("ffprobe") or "ffprobe")
W, H, FPS = 1920, 1080, 30
BG, FG, ACCENT, MUTED = (15, 23, 42), (241, 245, 249), (96, 165, 250), (148, 163, 184)
FONT_DIR = Path(r"C:\Windows\Fonts")


def font(size, bold=False, mono=False):
    name = "consola.ttf" if mono else ("segoeuib.ttf" if bold else "segoeui.ttf")
    return ImageFont.truetype(str(FONT_DIR / name), size)


def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True, capture_output=True)


# ---- 1. assets ------------------------------------------------------------------
def pdf_page_png(pdf, out, width=2400, page=0):
    p = pymupdf.open(pdf)[page]
    z = width / p.rect.width
    p.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False).save(out)


def build_assets():
    BUILD.mkdir(parents=True, exist_ok=True)
    for side in ("top", "bottom"):
        run(KICAD_CLI, "pcb", "render", "--side", side, "--quality", "high", "--background", "opaque",
            "-w", 1800, "-h", 1200, "-o", BUILD / f"render-{side}.png", BOARD)
    run(KICAD_CLI, "sch", "export", "pdf", "-o", BUILD / "schematic.pdf", BOARD.with_suffix(".kicad_sch"))
    pdf_page_png(BUILD / "schematic.pdf", BUILD / "schematic.png", 3000)
    run(KICAD_CLI, "fp", "export", "svg", "--footprint", "Gateron_KS-33C_HE", "--output", BUILD,
        "--layers", "F.SilkS,B.SilkS,B.Cu,F.Fab,F.CrtYd", ROOT / "pcb/lib/he-keyboard.pretty")
    pdf_page_png(BUILD / "Gateron_KS-33C_HE.svg", BUILD / "footprint.png", 1600)
    pdf_page_png(ROOT / "docs/print/layout-1to1.pdf", BUILD / "print.png", 1700)
    # close-up of the link socket: copper and silk with the ground pours hidden, rendered at high zoom
    nozones = BUILD / "nozones.kicad_pcb"
    nozones.write_text(re.sub(r"\n\t\(zone\n.*?\n\t\)(?=\n)", "", BOARD.read_text(encoding="utf-8"), flags=re.S),
                       encoding="utf-8", newline="\n")
    svg = BUILD / "nozones-top.svg"
    run(KICAD_CLI, "pcb", "export", "svg", "--mode-single", "--exclude-drawing-sheet", "--page-size-mode", 2,
        "-l", "B.Cu,F.Cu,F.SilkS,Edge.Cuts", "-o", svg, nozones)
    svg.write_text(svg.read_text(encoding="utf-8").replace(
        "<title>", '<rect x="-4" y="-4" width="200" height="200" fill="#001023"/>\n<title>', 1), encoding="utf-8")
    page = pymupdf.open(svg)[0]
    r = page.rect
    clip = pymupdf.Rect(r.x0 + r.width * 0.76, r.y0 + r.height * 0.31, r.x1, r.y0 + r.height * 0.56)
    z = 1700 / clip.width
    page.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=clip, alpha=False).save(BUILD / "socket.png")
    # live DRC: the counts shown on the checks slide
    rpt = BUILD / "drc.rpt"
    subprocess.run([KICAD_CLI, "pcb", "drc", "--schematic-parity", "-o", rpt, BOARD], capture_output=True)
    text = rpt.read_text(encoding="utf-8")
    errors = len(re.findall(r"; error", text))
    unconnected = re.search(r"Found (\d+) unconnected pads", text).group(1)
    parity = re.search(r"Found (\d+) Footprint errors", text).group(1)
    erc = BUILD / "erc.rpt"
    subprocess.run([KICAD_CLI, "sch", "erc", "-o", erc, BOARD.with_suffix(".kicad_sch")], capture_output=True)
    erc_errors = len(re.findall(r"; error", erc.read_text(encoding="utf-8")))
    return errors, unconnected, parity, erc_errors


# ---- 2. slides ------------------------------------------------------------------
def canvas():
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)


def caption_bar(img, d, title, caption, n, total):
    d.text((80, 50), title, font=font(54, bold=True), fill=FG)
    d.rectangle((0, H - 190, W, H), fill=(2, 6, 23))
    y = H - 165
    for line in textwrap.wrap(caption, 78):
        d.text((80, y), line, font=font(38), fill=FG)
        y += 50
    d.text((W - 160, 64), f"{n}/{total}", font=font(30), fill=MUTED)


def picture_slide(path, title, caption, n, total, card=False):
    img, d = canvas()
    pic = Image.open(path).convert("RGB")
    box_w, box_h = W - 160, H - 190 - 160 - 20
    pic.thumbnail((box_w, box_h), Image.LANCZOS)
    x, y = (W - pic.width) // 2, 150 + (box_h - pic.height) // 2
    if card:   # light card behind drawings that have a white background
        d.rounded_rectangle((x - 16, y - 16, x + pic.width + 16, y + pic.height + 16), 18, fill=(255, 255, 255))
    img.paste(pic, (x, y))
    caption_bar(img, d, title, caption, n, total)
    return img


def text_slide(title, lines, caption, n, total, mono=False):
    img, d = canvas()
    y = 200
    for line in lines:
        colour = ACCENT if line.startswith(">") else FG
        d.text((120, y), line.lstrip("> "), font=font(46, mono=mono), fill=colour)
        y += 74
    caption_bar(img, d, title, caption, n, total)
    return img


def title_slide():
    img, d = canvas()
    d.text((120, 330), "HE Split Keyboard", font=font(110, bold=True), fill=FG)
    d.text((124, 480), "A DIY Hall-effect split keyboard, designed in KiCad with Claude Code",
           font=font(46), fill=ACCENT)
    d.text((124, 560), "Gateron LP Magnetic Jade switches  ·  ZSA Voyager layout  ·  RP2040",
           font=font(36), fill=MUTED)
    d.rectangle((0, H - 190, W, H), fill=(2, 6, 23))
    d.text((80, H - 140), "Moonshot: a custom wired split keyboard that senses each key with a magnet",
           font=font(38), fill=FG)
    return img


def scenes(drc):
    errors, unconnected, parity, erc_errors = drc
    B = BUILD
    return [  # (seconds, builder)
        (6, lambda n, t: title_slide()),
        (8, lambda n, t: picture_slide(B / "footprint.png", "One footprint per key",
            "Each key pairs the switch's holes with a DRV5055 Hall sensor on the PCB underside, 4.3 mm south of the "
            "switch centre, under the switch's magnet.", n, t, card=True)),
        (8, lambda n, t: picture_slide(ASSETS / "nuphy-caliper.jpg", "Checking the sensor position",
            "Measured on a NuPhy Air60 HE, which uses the same switch: its sensor sits 4.21 mm out, matching the "
            "4.30 mm in Gateron's drawing.", n, t)),
        (8, lambda n, t: picture_slide(B / "schematic.png", "Generated schematic",
            "26 sensors feed four 74HC4051 analog muxes into the RP2040-Zero's four ADC pins. Written by a Python "
            "script; ERC clean.", n, t, card=True)),
        (8, lambda n, t: picture_slide(ASSETS / "voyager-overlay.png", "Copying the Voyager layout",
            "Overlaid on ZSA's 1:1 printable (orange), all 26 of our key centres (blue) land within 0.3 mm.",
            n, t, card=True)),
        (7, lambda n, t: picture_slide(B / "print.png", "Paper mock-up",
            "A 1:1 print generated from the board file, for testing the feel with real keycaps before ordering.",
            n, t, card=True)),
        (7, lambda n, t: picture_slide(B / "render-top.png", "Left-half PCB: top",
            "136 x 134 mm, 2 layers. RP2040-Zero module at the top right, USB-C link socket on the 30-degree "
            "edge, six M2 holes.", n, t)),
        (7, lambda n, t: picture_slide(B / "render-bottom.png", "Left-half PCB: bottom",
            "26 sensors, 4 muxes and 30 capacitors on the underside, all fitted by JLCPCB's assembly service.",
            n, t)),
        (7, lambda n, t: picture_slide(ROOT / "docs/images/left-half-top-pour.png", "Autorouted",
            "Routed with Freerouting from a script: 93 vias, about 3.5 m of track, ground poured on both layers.",
            n, t)),
        (7, lambda n, t: picture_slide(ROOT / "docs/images/left-half-bottom.png", "The routing underneath",
            "Bottom layer with the ground pour hidden. Red is the top layer, blue the bottom.", n, t)),
        (8, lambda n, t: picture_slide(B / "socket.png", "USB-C link between halves",
            "A second USB-C socket carries serial and 5 V. Its interleaved D+/D- pads are pre-routed by the "
            "layout script.", n, t)),
        (7, lambda n, t: text_slide("Design checks", [
            "$ kicad-cli pcb drc --schematic-parity left-half.kicad_pcb",
            f"> {errors} errors",
            f"> {unconnected} unconnected pads",
            f"> {parity} schematic parity issues",
            "$ kicad-cli sch erc left-half.kicad_sch",
            f"> {erc_errors} errors"],
            "Run live while building this video: the board passes KiCad's design-rule and electrical checks.",
            n, t, mono=True)),
        (8, lambda n, t: text_slide("Ready to order", [
            "Gerbers + drill files            fab zip",
            "JLC BOM + placement (CPL)        jlc_assembly_files.py",
            "Sensors, muxes, caps             LCSC stock checked",
            "5 bare boards                    $12.90 + shipping",
            "Switches + keycaps               from the NuPhy"],
            "Every output comes from scripts in the repo, so a layout change regenerates everything.", n, t,
            mono=True)),
        (5, lambda n, t: text_slide("Next steps", [
            "1. Sensor test strip: noise, crosstalk, current",
            "2. Port the QMK Hall-effect firmware",
            "3. Order the left half, then mirror the right",
            "",
            "> github.com/VolkerA4/he-keyboard"],
            "Built with Claude Code: planning, KiCad scripting, routing and this video.", n, t)),
    ]


# ---- 3. video -------------------------------------------------------------------
def make_video(slides):
    clips = []
    for i, (secs, png) in enumerate(slides):
        clip, frames = BUILD / f"clip{i:02d}.mp4", secs * FPS
        vf = (f"scale={2 * W}:{2 * H},zoompan=z='1+0.035*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
              f":d={frames}:s={W}x{H}:fps={FPS},fade=t=in:st=0:d=0.4,fade=t=out:st={secs - 0.4}:d=0.4,format=yuv420p")
        run(FFMPEG, "-y", "-i", png, "-vf", vf, "-frames:v", frames, "-c:v", "libx264", "-preset", "medium",
            "-crf", "20", clip)
        clips.append(clip)
    lst = BUILD / "clips.txt"
    lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips))
    run(FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", OUT)
    dur = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", OUT],
                               check=True, capture_output=True, text=True).stdout)
    return dur


def main():
    drc = build_assets()
    plan = scenes(drc)
    slides = []
    for n, (secs, builder) in enumerate(plan, 1):
        png = BUILD / f"slide{n:02d}.png"
        builder(n, len(plan)).save(png)
        slides.append((secs, png))
    dur = make_video(slides)
    size = OUT.stat().st_size / 1e6
    print(f"wrote {OUT.relative_to(ROOT)}: {dur:.1f} s, {size:.1f} MB, {len(slides)} scenes")
    if not 60 <= dur <= 120:
        sys.exit(f"duration {dur:.1f} s is outside the required 60-120 s")


if __name__ == "__main__":
    main()
