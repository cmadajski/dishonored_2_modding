"""Sample device-wide RX 7800 XT VRAM, not process usage. CSV to stdout."""

import argparse
import csv
from pathlib import Path
import statistics
import sys
import time


PERIOD_NS = 250_000_000


def device_info(card):
    device = card / "device"
    if (device / "driver").resolve(strict=True).name != "amdgpu":
        raise ValueError("expected an amdgpu card")
    ids = tuple(int((device / key).read_text(), 16) for key in ("vendor", "device"))
    if ids != (0x1002, 0x747E):
        raise ValueError("not the baseline AMD PCI device; check the card number")
    total = int((device / "mem_info_vram_total").read_text())
    if total <= 0:
        raise ValueError("invalid VRAM capacity")
    return device / "mem_info_vram_used", total


def sample(card, seconds, output):
    used, total = device_info(card)
    writer = csv.writer(output)
    writer.writerow(["unix_ns", "elapsed_ns", "device_vram_bytes", "total_bytes"])
    readings = []
    start = time.monotonic_ns()
    while True:
        now = time.monotonic_ns()
        value = int(used.read_text())
        if not 0 <= value <= total:
            raise ValueError("invalid VRAM reading")
        writer.writerow([time.time_ns(), now - start, value, total])
        output.flush()
        readings.append(value)
        if now - start >= seconds * 1_000_000_000:
            break
        time.sleep(max(0, now + PERIOD_NS - time.monotonic_ns()) / 1e9)
    print(f"Device-wide bytes: median {statistics.median(readings)}, "
          f"sampled peak {max(readings)} / {total} ({max(readings) / total:.1%})", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", type=Path, help="e.g. /sys/class/drm/card1")
    parser.add_argument("--seconds", type=int, default=80)
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("--seconds must be positive")
    try:
        sample(args.card, args.seconds, sys.stdout)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
