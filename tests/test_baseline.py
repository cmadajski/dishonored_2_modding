import hashlib
from pathlib import Path
import struct
import subprocess

import pytest

from tools import baseline


def test_depot_payload():
    # ContentManifestPayload, one file with a nested chunk and one directory.
    file = b"\x0a\x03a\\b\x10\x01\x18\x00\x2a\x14" + b"f" * 20 + b"\x32\x02xx"
    payload = b"\x0a" + bytes([len(file)]) + file + b"\x0a\x05\x0a\x01a\x18\x40"
    data = b"\xd0\x17\xf6\x71" + struct.pack("<I", len(payload)) + payload + b"\xbe\x12\x48\x1f"
    assert dict(baseline.depot_files(data)) == {"a/b": (1, "66" * 20)}
    with pytest.raises(ValueError, match="length"):
        list(baseline.depot_files(data[:-5]))


@pytest.mark.parametrize("data", [b"\x80", b"\x0a\x04a", b"\x0d"])
def test_bad_fields(data):
    with pytest.raises(ValueError):
        list(baseline.fields(data))


def test_unknown_build(tmp_path):
    app = dict(InstalledDepots={}, appid="403640", installdir="Dishonored2", StateFlags="4", buildid="0")
    with pytest.raises(ValueError, match="unknown build"):
        baseline.expected_files(tmp_path, app)


def test_dirty_install(tmp_path):
    file = tmp_path / "a.index"
    file.write_bytes(b"abc")
    (tmp_path / "empty.cfg").touch()
    expected = {"a.index": (3, hashlib.sha1(b"abc").hexdigest()), "empty.cfg": (0, "0" * 40)}
    assert baseline.scan(tmp_path, expected)["a.index"]["sha256"] == hashlib.sha256(b"abc").hexdigest()
    file.write_bytes(b"xyz")
    with pytest.raises(ValueError, match="depot mismatch"):
        baseline.scan(tmp_path, expected)
    file.unlink()
    with pytest.raises(ValueError, match="missing"):
        baseline.scan(tmp_path, expected)
    (tmp_path / "proxy.dll").touch()
    with pytest.raises(ValueError, match="proxy.dll"):
        baseline.scan(tmp_path, expected)


def test_case_and_symlink(tmp_path):
    (tmp_path / "Test").touch()
    alias = tmp_path / "test"
    alias.touch()
    with pytest.raises(ValueError, match="ambiguous"):
        baseline.scan(tmp_path)
    alias.unlink()
    (tmp_path / "link").symlink_to(tmp_path)
    with pytest.raises(ValueError, match="symlink"):
        baseline.scan(tmp_path)


def test_output_escapes(tmp_path):
    steam = tmp_path / "Steam"
    steam.mkdir()
    link = tmp_path / "alias"
    link.symlink_to(steam)
    for work in [steam, link / "new", Path(__file__).parent]:
        with pytest.raises(ValueError, match="outside"):
            baseline.check_work(work, steam)


def test_backup_restore_rejects_corruption(tmp_path, monkeypatch):
    game = tmp_path / "game"
    game.mkdir()
    (game / "master.index").write_bytes(b"unchanged")
    records = {"game": baseline.scan(game)}
    run = tmp_path / "run"
    run.mkdir()
    # Ordinary CI filesystems may lack CoW. Corrupt only the disposable restore.
    real_run = subprocess.run

    def copy(cmd, **kwargs):
        assert cmd[1] == "--reflink=always" and cmd[-1].is_relative_to(run)
        real_run([cmd[0], *cmd[2:]], **kwargs)
        if cmd[-2] != game:
            (cmd[-1] / "master.index").write_bytes(b"bad")

    monkeypatch.setattr(subprocess, "run", copy)
    with pytest.raises(ValueError, match="restore mismatch"):
        baseline.backup_and_check({"game": game}, records, run)
    assert baseline.scan(game) == baseline.scan(run / "backup/game") == records["game"]
