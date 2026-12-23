"""Screen MangoHud 0.8.4 raw logs. One route, one condition, no captures."""

import argparse
from bisect import bisect_right
import csv
import json
import math
from pathlib import Path
import statistics


SECOND = 1_000_000_000  # elapsed is nanoseconds; frametime is milliseconds
START = SECOND
END = 61 * SECOND


def read_samples(lines):
    rows = csv.reader(lines)
    # Skip optional version and system info. Never copy system info into results.
    header = next((r for r in rows if r[:2] == ["fps", "frametime"]), [])
    if "elapsed" not in header:
        raise ValueError("expected raw fps,frametime,...,elapsed CSV")
    timestamp = header.index("elapsed")
    times, frames = [], []
    for row in rows:
        if len(row) != len(header):
            raise ValueError("incomplete or repeated CSV")
        ns, ms = int(row[timestamp]), float(row[1])
        if ns < 0 or not math.isfinite(ms) or ms <= 0:
            raise ValueError("invalid elapsed or frametime")
        if times:
            delta = ns - times[-1]
            if delta <= 0 or abs(delta / 1e6 - ms) > 2:
                raise ValueError("timestamp drift, averaging or missing sample")
        times.append(ns)
        frames.append(ms)
    if not times or times[0] > START or times[-1] < END:
        raise ValueError("log does not cover the full (1, 61] second route")
    span = (times[-1] - times[0]) / 1e6
    if abs(math.fsum(frames[1:]) - span) > span * 0.001:
        raise ValueError("summed frametimes disagree with elapsed time")
    return times, frames


def measure(lines):
    times, frames = read_samples(lines)
    first, last = bisect_right(times, START), bisect_right(times, END)
    # For (s, s+1s], the count can drop only when a frame exits on the left.
    starts = [START, *times[first:bisect_right(times, END - SECOND)]]
    minimum = min(bisect_right(times, s + SECOND) - bisect_right(times, s) for s in starts)
    # Include both boundary-crossing intervals in the latency/stall assessment.
    values = sorted(frames[first:last + int(times[last - 1] < END)])
    percentiles = {f"p{p}_ms": values[math.ceil(p * len(values) / 100) - 1] for p in (50, 95, 99)}
    misses = sum(t > 1000 / 60 for t in values)
    floor = minimum >= 60 and percentiles["p99_ms"] <= 1000 / 60
    return {
        "frames_completed": last - first, "min_rolling_fps": minimum,
        **percentiles, "worst_ms": values[-1], "over_60hz_budget": misses,
        "over_33_33ms": sum(t > 1000 / 30 for t in values),
        "timing_only": "fail" if not floor else "review" if misses else "pass",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs="+")
    args = parser.parse_args()
    runs = []
    for path in args.logs:
        try:
            with path.open(newline="", encoding="utf-8-sig") as source:
                runs.append(measure(source))
        except (OSError, ValueError, csv.Error) as error:
            parser.error(f"unverified: {path}: {error}")
    ranges = {}
    for key in ("min_rolling_fps", "p50_ms", "p95_ms", "p99_ms", "worst_ms"):
        values = [r[key] for r in runs]
        ranges[key] = dict(min=min(values), median=statistics.median(values), max=max(values))
    print(json.dumps({"runs": runs, "ranges": ranges}, indent=2))


if __name__ == "__main__":
    main()
