# Demo video

[`he-keyboard-demo.mp4`](he-keyboard-demo.mp4): a 101-second walkthrough of the project, 1080p, with
captions burned into every scene. No narration.

Built by [`make_demo.py`](make_demo.py) from the repo's own files:
- **Fresh from KiCad:** the 3D renders, the schematic, the key footprint, the USB-C close-up, and a live DRC/ERC run whose results appear on the "Design checks" slide.
- **Reused:** the README board images and the 1:1 print.
- **`assets/`:** the NuPhy photos and the Voyager overlay.

## Rebuild

From the repo root:

```bash
python demo/make_demo.py
```

Needs:
- Python with Pillow and PyMuPDF
- ffmpeg and ffprobe on `PATH` (e.g. `winget install Gyan.FFmpeg`), or set `FFMPEG` / `FFPROBE`
- KiCad 10 (`kicad-cli`), or set `KICAD_CLI`

Intermediate files go to `demo/build/` (gitignored). The script checks the finished length with
ffprobe and exits with an error if it falls outside 60–120 seconds.
