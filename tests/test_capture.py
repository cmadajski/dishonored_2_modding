import json
from pathlib import Path
import struct

import pytest

from tools import capture


WINDOW = dict(pid=1234, address="0xabcdef", monitor=0, at=[0, 0], size=[2560, 1440],
              fullscreen=2, mapped=True, hidden=False, **{"class": "steam_app_403640"})
MONITOR = dict(id=0, name="DP-1", solitary="abcdef", x=0, y=0, width=2560, height=1440,
               scale=1, refreshRate=240.0, vrr=False, currentFormat="XRGB8888",
               colorManagementPreset="srgb")


def test_only_game_output():
    assert capture.game_output(WINDOW, [MONITOR])["output"] == "DP-1"
    for changes in ({"class": "other"}, {"hidden": True}, {"fullscreen": 0}, {"at": [1, 0]}):
        with pytest.raises(ValueError):
            capture.game_output(WINDOW | changes, [MONITOR])
    for changes in ({"id": 1}, {"solitary": "0"}, {"width": 1920}, {"scale": 2},
                    {"colorManagementPreset": "hdr"}):
        with pytest.raises(ValueError):
            capture.game_output(WINDOW, [MONITOR | changes])


def test_reject_changed_focus_and_wrong_size(tmp_path, monkeypatch):
    target = tmp_path / "shot.png"
    expected = capture.game_output(WINDOW, [MONITOR])
    observations = iter([expected, expected | {"output": "DP-2"}, expected, expected])
    monkeypatch.setattr(capture, "focused", lambda: next(observations))
    image = b"\x89PNG\r\n\x1a\n" + bytes(8) + struct.pack(">II", 1920, 1080)
    monkeypatch.setattr(capture.subprocess, "check_output", lambda args: image)
    for reason in ("changed", "dimensions"):
        with pytest.raises(ValueError, match=reason):
            capture.still(expected, target)
        assert not target.exists()


def test_only_completed_pair_is_published(tmp_path, monkeypatch):
    private = tmp_path / "shots"
    monkeypatch.setattr(capture, "OUTPUT", private)
    monkeypatch.setattr(capture, "focused", lambda: capture.game_output(WINDOW, [MONITOR]))
    monkeypatch.setattr(capture, "SETTLE_SECONDS", 0)
    monkeypatch.setattr(Path, "read_bytes", lambda path: b"")
    monkeypatch.setattr(Path, "read_text", lambda path: "Dishonored2.exe")

    def incomplete(window, path):
        if path.name == "settled.png":
            raise ValueError("lost focus")
        path.write_bytes(b"example")

    monkeypatch.setattr(capture, "still", incomplete)
    with pytest.raises(ValueError, match="lost focus"):
        capture.capture("street", "stills")
    assert not list(private.rglob("*.png"))
    monkeypatch.setattr(capture, "still", lambda w, path: path.write_bytes(b"example"))
    capture.capture("street", "stills")
    folder, = private.glob("street-stills-*")
    assert {p.name for p in folder.glob("*.png")} == {"fresh.png", "settled.png"}
    with (folder / "capture.json").open() as source:
        assert json.load(source)["status"] == "unverified"
