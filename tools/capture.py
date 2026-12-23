"""Operator-triggered stock still pair or short motion probe on Hyprland."""

import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import struct
import subprocess
import tempfile
import time


OUTPUT = Path.home() / ".local/share/d2-phase0/captures"
SIZE = [2560, 1440]
SETTLE_SECONDS = 12
CLIP_SECONDS = 5


def game_output(window, monitors):
    if (window.get("class") != "steam_app_403640" or not window["mapped"]
            or window["hidden"] or window["fullscreen"] != 2):
        raise ValueError("focus fullscreen Dishonored 2 first")
    m = next((item for item in monitors if item["id"] == window["monitor"]), None)
    if (not m or int(str(m["solitary"]), 16) != int(window["address"], 16)
            or window["at"] != [m["x"], m["y"]] or window["size"] != SIZE
            or [m["width"], m["height"]] != SIZE or m["scale"] != 1
            or m["colorManagementPreset"] != "srgb" or m["currentFormat"] != "XRGB8888"):
        raise ValueError("expected game alone on a native 1440p, scale 1, SDR output")
    return {"pid": window["pid"], "address": window["address"], "output": m["name"],
            "refresh_hz": m["refreshRate"], "vrr": m["vrr"], "size": SIZE}


def focused():
    def query(key):
        return json.loads(subprocess.check_output(["hyprctl", "-j", key]))
    return game_output(query("activewindow"), query("monitors"))


def check_focus(expected):
    if focused() != expected:
        raise ValueError("game window or output changed; discarding capture")


def still(window, path):
    check_focus(window)
    image = subprocess.check_output(["grim", "-o", window["output"], "-s", "1", "-t", "png", "-"])
    check_focus(window)
    if image[:8] != b"\x89PNG\r\n\x1a\n" or list(struct.unpack(">II", image[16:24])) != SIZE:
        raise ValueError("invalid PNG dimensions")
    path.write_bytes(image)


def motion(window, path):
    if shutil.disk_usage(path.parent).free < 12 * 1024**3:
        raise ValueError("insufficient free space for lossless capture")
    check_focus(window)
    args = ["wf-recorder", "-o", window["output"], "-D", "-c", "ffv1", "-x", "bgr0", "-f", path]
    with subprocess.Popen(args, stdin=subprocess.DEVNULL, start_new_session=True) as recorder:
        try:
            end = time.monotonic() + CLIP_SECONDS
            while time.monotonic() < end:
                if recorder.poll() is not None:
                    raise ValueError("recorder exited early")
                time.sleep(0.15)
                check_focus(window)
        finally:
            recorder.send_signal(signal.SIGINT)
            try:
                recorder.wait(timeout=10)
            except subprocess.TimeoutExpired:
                recorder.kill()
                raise
        if recorder.returncode:
            raise ValueError(f"recorder exited {recorder.returncode}")


def capture(route, mode):
    window = focused()
    proc = Path("/proc") / str(window["pid"])
    if (proc / "comm").read_text().strip().casefold() != "dishonored2.exe":
        raise ValueError("unexpected game process")
    if (b"com_showloadingscreen" in (proc / "cmdline").read_bytes().lower()
            or b"libmangohud" in (proc / "maps").read_bytes().lower()
            or any(v.startswith(b"DXVK_HUD=") for v in (proc / "environ").read_bytes().split(b"\0"))):
        raise ValueError("remove the intro skip and diagnostic overlays for the image pass")
    OUTPUT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (OUTPUT / ".lock").open("a") as lock, tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        folder = Path(tmp)
        now = datetime.now(timezone.utc)
        stamp = now.strftime("%Y%m%dT%H%M%S.%fZ")
        info = dict(window, route=route, mode=mode, utc=stamp, status="unverified")
        if mode == "stills":
            start = time.monotonic()
            still(window, folder / "fresh.png")
            time.sleep(max(0, start + SETTLE_SECONDS - time.monotonic()))
            info["settle_seconds"] = time.monotonic() - start
            still(window, folder / "settled.png")
        else:
            motion(window, folder / "motion.mkv")
        (folder / "capture.json").write_text(json.dumps(info, indent=2) + "\n")
        target = OUTPUT / f"{route}-{mode}-{stamp}"
        folder.rename(target)
        print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", choices=["street", "harbour"])
    parser.add_argument("mode", choices=["stills", "motion"])
    parser.add_argument("--delay", type=int, choices=range(31), metavar="0-30", default=0)
    args = parser.parse_args()
    os.umask(0o077)
    time.sleep(args.delay)
    try:
        capture(args.route, args.mode)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.error(f"no accepted capture: {error}")
