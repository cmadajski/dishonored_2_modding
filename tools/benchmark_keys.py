"""Install/remove session-only Hyprland 0.57 Lua bindings for this checkout."""

import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys


KEYS = {
    "F1": "harbour stills",
    "F2": "harbour motion",
    "F3": "street stills",
    "F4": "street motion",
    "F6": "VRAM 80s",
}


def commands(bindings, enable):
    """Check all keys before touching any. Never unbind someone else's shortcut."""
    result = []
    for key, action in KEYS.items():
        label = f"D2 stock: {action}"
        occupied = [b for b in bindings if b["modmask"] == 64 and b["key"].upper() == key]
        ours = len(occupied) == 1 and occupied[0].get("description") == label
        if occupied and not ours:
            if enable:
                raise ValueError(f"Super+{key} already bound; no changes made")
            continue
        if ours == enable:
            continue
        if enable:
            cmd = shlex.join([sys.executable, "-B", str(Path(__file__).resolve()), key])
            result.append(f'hl.bind("SUPER + {key}", hl.dsp.exec_cmd({json.dumps(cmd)}), '
                          f'{{description = "{label}"}})')
        else:
            result.append(f'hl.unbind("SUPER + {key}")')
    return result


def configure(enable):
    def pending():
        return commands(json.loads(subprocess.check_output(["hyprctl", "-j", "binds"])), enable)
    changes = pending()
    if changes:
        subprocess.run(["hyprctl", "eval", "; ".join(changes)], check=True)
    if pending():
        raise ValueError("Hyprland did not apply the requested bindings")
    print("D2 session shortcuts enabled" if enable else "D2 session shortcuts removed")


def trigger(key):
    # Hyprland executes this file directly; wf-recorder may be installed per user.
    import capture
    import vram

    os.environ["PATH"] = f"{Path.home()}/.local/bin:{os.environ['PATH']}"
    action = KEYS[key]
    if key != "F6":
        capture.capture(*action.split())
    else:
        window = capture.focused()
        proc = Path("/proc") / str(window["pid"])
        if b"libmangohud" not in (proc / "maps").read_bytes().lower():
            raise ValueError("Enable MangoHud for the timing pass")
        capture.OUTPUT.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (capture.OUTPUT / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
            with (capture.OUTPUT / f"vram-{stamp}.csv").open("x") as output:
                vram.sample(Path("/sys/class/drm/card1"), 80, output)
    # No notification while a shot, clip or timing interval is being collected.
    notify(f"Saved {action}")


def notify(message):
    subprocess.run(["notify-send", "-t", "1800", "D2 benchmark", message], check=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["on", "off", *KEYS])
    action = parser.parse_args().action
    os.umask(0o077)
    try:
        if action in KEYS:
            trigger(action)
        else:
            configure(action == "on")
    except BlockingIOError:
        # A repeated trigger must not put a notification over a pending image.
        sys.exit("Capture already in progress")
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        if action in KEYS:
            notify(f"Capture failed: {exc}")
        sys.exit(str(exc))
