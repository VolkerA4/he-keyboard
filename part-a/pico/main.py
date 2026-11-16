# Part A Hall sensor test rig - MicroPython for Raspberry Pi Pico (RP2040) / Pico 2.
#
# Reads DRV5055 linear Hall sensors on ADC0-2 (GP26-28), or up to 16 sensors through
# a CD74HC4067 mux on ADC0. Talk to it over USB serial (Thonny shell, PuTTY, or
# host/log_sweep.py). Type `h` for commands.

import sys
import time
import select
from machine import ADC, Pin

# ---- config ---------------------------------------------------------------

VCC = 3.3  # sensor supply; DRV5055 is ratiometric so only the mid-point matters

# One entry per sensor: (label, source, sensitivity in mV/mT at 3.3 V).
# source is an ADC GPIO (26/27/28) in direct mode, or a mux input (0-15) in mux mode.
# DRV5055 at 3.3 V: A1 60, A2 30, A3 15, A4 7.5 mV/mT.
SENSORS = [
    ("W",   26, 15.0),  # west neighbour, 18.00 mm pitch
    ("DUT", 27, 15.0),  # centre switch
    ("E",   28, 15.0),  # east neighbour, 19.05 mm pitch
]

USE_MUX = False
MUX_SIGNAL_PIN = 26              # CD74HC4067 SIG -> ADC0
MUX_SELECT_PINS = (2, 3, 4, 5)   # S0..S3
MUX_SETTLE_US = 10

# Pico (non-W) only: GP23 high puts the on-board SMPS in PWM mode, which lowers
# ADC noise noticeably. On a Pico W / Pico 2 W this pin is the radio, so leave it.
SMPS_PWM_PIN = 23

# ---------------------------------------------------------------------------

if SMPS_PWM_PIN is not None:
    Pin(SMPS_PWM_PIN, Pin.OUT, value=1)

if USE_MUX:
    _mux_adc = ADC(MUX_SIGNAL_PIN)
    _mux_sel = [Pin(p, Pin.OUT, value=0) for p in MUX_SELECT_PINS]

    def _make_reader(ch):
        def read():
            for bit, pin in enumerate(_mux_sel):
                pin.value((ch >> bit) & 1)
            time.sleep_us(MUX_SETTLE_US)
            return _mux_adc.read_u16() >> 4
        return read
else:
    def _make_reader(gpio):
        adc = ADC(gpio)
        return lambda: adc.read_u16() >> 4  # read_u16 is 12-bit scaled to 16

LABELS = [s[0] for s in SENSORS]
READERS = [_make_reader(s[1]) for s in SENSORS]
SENS = [s[2] for s in SENSORS]


def to_mt(counts, sens):
    # 0 mT sits at mid-supply; positive = output above VCC/2.
    return (counts / 4095 - 0.5) * VCC * 1000 / sens


_poll = select.poll()
_poll.register(sys.stdin, select.POLLIN)


def key_waiting():
    return bool(_poll.poll(0))


def cmd_stats(n=2000):
    """Mean / std / min / max over n samples per sensor."""
    k = len(READERS)
    s = [0] * k
    s2 = [0] * k
    lo = [4095] * k
    hi = [0] * k
    for _ in range(n):
        for i, rd in enumerate(READERS):
            v = rd()
            s[i] += v
            s2[i] += v * v
            if v < lo[i]:
                lo[i] = v
            if v > hi[i]:
                hi[i] = v
    for i in range(k):
        mean = s[i] / n
        std = max(s2[i] / n - mean * mean, 0) ** 0.5
        print("STATS,%s,%.2f,%.2f,%d,%d,%.2f" % (LABELS[i], mean, std, lo[i], hi[i], to_mt(mean, SENS[i])))
    print("END")


def cmd_peak(secs=5.0):
    """Track min/max while you press keys - gives rest and bottom-out readings."""
    k = len(READERS)
    lo = [4095] * k
    hi = [0] * k
    print("# pressing window %.1f s - bottom out each key a few times" % secs)
    end = time.ticks_add(time.ticks_ms(), int(secs * 1000))
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        for i, rd in enumerate(READERS):
            v = rd()
            if v < lo[i]:
                lo[i] = v
            if v > hi[i]:
                hi[i] = v
    for i in range(k):
        print("PEAK,%s,%d,%d,%.2f,%.2f,%d" % (
            LABELS[i], lo[i], hi[i], to_mt(lo[i], SENS[i]), to_mt(hi[i], SENS[i]), hi[i] - lo[i]))
    print("END")


def cmd_watch(hz=20):
    """Live readings until any key + Enter."""
    print("# watching - send any line to stop")
    print("W," + ",".join(LABELS))
    period = int(1000 / hz)
    while not key_waiting():
        t0 = time.ticks_ms()
        vals = [rd() for rd in READERS]
        print("W," + ",".join("%d" % v for v in vals))
        dt = period - time.ticks_diff(time.ticks_ms(), t0)
        if dt > 0:
            time.sleep_ms(dt)
    sys.stdin.readline()
    print("END")


def cmd_rate(scans=1000):
    """Full-scan rate. MicroPython is far slower than C firmware - this is a floor, not a target."""
    t0 = time.ticks_us()
    for _ in range(scans):
        for rd in READERS:
            rd()
    us = time.ticks_diff(time.ticks_us(), t0)
    print("RATE,%.0f,%.1f" % (scans * 1e6 / us, us / (scans * len(READERS))))
    print("END")


HELP = """# commands:
#   s [n]     stats over n samples (default 2000)
#   p [secs]  peak capture while pressing keys (default 5)
#   w         live watch (send any line to stop)
#   r         scan-rate check
#   h         this help"""


def main():
    print("# HE test rig ready: sensors %s, mux=%s" % (",".join(LABELS), USE_MUX))
    print(HELP)
    while True:
        line = sys.stdin.readline().strip()
        if not line:
            continue
        parts = line.split()
        c, args = parts[0].lower(), parts[1:]
        try:
            if c == "s":
                cmd_stats(int(args[0]) if args else 2000)
            elif c == "p":
                cmd_peak(float(args[0]) if args else 5.0)
            elif c == "w":
                cmd_watch()
            elif c == "r":
                cmd_rate()
            elif c == "h":
                print(HELP)
            else:
                print("# unknown command %r" % c)
        except Exception as e:
            print("# error: %s" % e)
            print("END")


main()
