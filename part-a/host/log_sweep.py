"""Travel sweep logger for the Part A Hall sensor rig.

Seat a depth gauge on the switch, type its actual depth, and this asks the Pico for
averaged readings and appends them to a CSV. Afterwards it prints counts-vs-travel
per sensor and, if matplotlib is installed, plots it.

    pip install pyserial matplotlib
    python log_sweep.py COM5 --out sweep_a3.csv
"""

import argparse
import csv
import sys
import time

import serial


def query(port, cmd, prefix, timeout=10.0):
    """Send a command and collect `prefix,...` lines until END."""
    port.reset_input_buffer()
    port.write((cmd + "\n").encode())
    rows = []
    deadline = time.time() + timeout
    while time.time() < deadline:
        line = port.readline().decode(errors="replace").strip()
        if not line:
            continue
        if line == "END":
            return rows
        if line.startswith(prefix + ","):
            rows.append(line.split(",")[1:])
        elif line.startswith("#"):
            print(line)
    raise TimeoutError(f"no END after {cmd!r} - is main.py running on the Pico?")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port", help="serial port, e.g. COM5 or /dev/ttyACM0")
    ap.add_argument("--out", default="sweep.csv")
    ap.add_argument("--samples", type=int, default=2000)
    args = ap.parse_args()

    port = serial.Serial(args.port, 115200, timeout=0.5)
    time.sleep(0.5)

    results = []  # (depth_mm, label, mean, std, mT)
    print("Enter the gauge depth in mm (0 = switch at rest), 'p' for a press/peak capture, blank to finish.")
    while True:
        entry = input("depth mm> ").strip().lower()
        if not entry:
            break
        if entry == "p":
            for label, lo, hi, lo_mt, hi_mt, span in query(port, "p 5", "PEAK", timeout=15):
                print(f"  {label:>4}: rest/min {lo:>5}  bottom/max {hi:>5}  span {span:>5} counts  ({lo_mt} .. {hi_mt} mT)")
            continue
        try:
            depth = float(entry)
        except ValueError:
            print("  not a number")
            continue
        for label, mean, std, lo, hi, mt in query(port, f"s {args.samples}", "STATS"):
            results.append((depth, label, float(mean), float(std), float(mt)))
            print(f"  {label:>4}: {float(mean):8.1f} counts  std {float(std):5.2f}  {float(mt):7.2f} mT")

    port.close()
    if not results:
        return

    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["depth_mm", "sensor", "mean_counts", "std_counts", "mT"])
        w.writerows(results)
    print(f"\nwrote {len(results)} rows to {args.out}")

    labels = sorted({r[1] for r in results})
    for label in labels:
        pts = sorted((r[0], r[2], r[3]) for r in results if r[1] == label)
        span = pts[-1][1] - pts[0][1]
        noise = max(p[2] for p in pts)
        print(f"{label}: {pts[0][1]:.0f} -> {pts[-1][1]:.0f} counts over {pts[0][0]}-{pts[-1][0]} mm "
              f"(span {span:.0f}, worst std {noise:.2f}, ~{abs(span) / max(noise, 0.01):.0f} noise-steps)")

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("(install matplotlib for a plot)")
        return
    for label in labels:
        pts = sorted((r[0], r[2]) for r in results if r[1] == label)
        plt.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=label)
    plt.xlabel("travel (mm)")
    plt.ylabel("ADC counts (12-bit)")
    plt.title("Hall sensor output vs travel")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.show()


if __name__ == "__main__":
    sys.exit(main())
