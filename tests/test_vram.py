import csv
import io

import pytest

from tools import vram


def test_sample_and_wrong_card(tmp_path, monkeypatch):
    device = tmp_path / "device"
    device.mkdir()
    (device / "amdgpu").mkdir()
    (device / "driver").symlink_to("amdgpu")
    (device / "vendor").write_text("0x1002")
    (device / "device").write_text("0x747e")
    (device / "mem_info_vram_total").write_text("10000")
    (device / "mem_info_vram_used").write_text("4200")
    ticks = [0]
    monkeypatch.setattr(vram.time, "monotonic_ns", lambda: ticks[-1])
    monkeypatch.setattr(vram.time, "sleep", lambda s: ticks.append(ticks[-1] + int(1e9 * s)))
    output = io.StringIO()
    vram.sample(tmp_path, 1, output)
    rows = list(csv.DictReader(output.getvalue().splitlines()))
    assert [int(r["elapsed_ns"]) for r in rows] == [250_000_000 * i for i in range(5)]
    assert all(r["device_vram_bytes"] == "4200" and r["total_bytes"] == "10000" for r in rows)
    (device / "device").write_text("0x0000")
    with pytest.raises(ValueError, match="PCI device"):
        vram.device_info(tmp_path)
