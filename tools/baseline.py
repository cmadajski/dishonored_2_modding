"""Audit one known Steam installation. Never write or restore into Steam."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from datetime import datetime, timezone

import vdf


BUILD = "17576867"
# English depots: manifest ID and SHA-256 of the local cleartext cache file.
# These pin the observed baseline, NOT a Steam signature or download service.
DEPOTS = {
    "531331": ("2963729611279531718", "b326974dd085378986e97a74da30b61b31216b2fae32017db1b8f2a230219fe2"),
    "531332": ("323898925697266621", "32436985337f55b2bfd848d75f4bf6eff384b107982e1e2ff66344a356aca18d"),
    "531333": ("3073290089482226863", "06d25ad1ec889ae751b95d88e2680aaad85e5fdd3a7ea73e971ee707e7578a4d"),
    "531614": ("2793343286160593659", "9d02f149624045e91374285eb8f8c0beff90641ed2fbfdd7fa2523f8dff0a9ae"),
}


def fields(data):
    """Only the varints and length-delimited fields of ContentManifestPayload.

    https://github.com/SteamDatabase/Protobufs/blob/master/steam/content_manifest.proto
    Chunk records are opaque; never interpret a depot filename as a local path.
    """
    pos = 0

    def varint():
        nonlocal pos
        result = 0
        for shift in range(0, 64, 7):
            if pos >= len(data):
                break
            byte = data[pos]
            pos += 1
            result |= (byte & 127) << shift
            if byte < 128:
                return result
        raise ValueError("bad manifest varint")

    while pos < len(data):
        tag = varint()
        if tag & 7 == 0:
            yield tag >> 3, varint()
        elif tag & 7 == 2:
            size = varint()
            if pos + size > len(data):
                raise ValueError("truncated manifest field")
            yield tag >> 3, data[pos : pos + size]
            pos += size
        else:
            raise ValueError("unexpected manifest wire type")


def depot_files(data):
    if len(data) < 8 or data[:4] != b"\xd0\x17\xf6\x71":
        raise ValueError("unsupported depot cache")
    end = 8 + struct.unpack_from("<I", data, 4)[0]
    if end > len(data) or data[end : end + 4] != b"\xbe\x12\x48\x1f":
        raise ValueError("bad manifest payload length")
    for tag, record in fields(data[8:end]):
        if tag != 1:
            raise ValueError("unexpected mapping")
        mapping = dict(fields(record))
        if not mapping[3] & 64:  # not a directory
            name = mapping[1].decode().replace("\\", "/")
            yield name, (mapping[2], mapping[5].hex())


def expected_files(steam, app):
    depots = {key: value["manifest"] for key, value in app["InstalledDepots"].items()}
    if (app["appid"], app["installdir"], app["StateFlags"], app["buildid"]) != (
        "403640", "Dishonored2", "4", BUILD
    ) or depots != {key: value[0] for key, value in DEPOTS.items()}:
        raise ValueError("unknown build, incomplete install or different depots")
    expected = {}
    for depot, (manifest, sha) in DEPOTS.items():
        data = (steam / "depotcache" / f"{depot}_{manifest}.manifest").read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(f"unrecognized cached manifest: {depot}")
        for name, spec in depot_files(data):
            if name in expected:
                raise ValueError(f"duplicate depot file: {name}")
            expected[name] = spec
    if sum(size for size, _ in expected.values()) != int(app["SizeOnDisk"]):
        raise ValueError("installation size does not match depots")
    return expected


def paths(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"expected real directory: {root}")
    seen = set()
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        key = name.replace("\\", "/").casefold()
        if key in seen or path.is_symlink():
            raise ValueError(f"ambiguous path or symlink: {path}")
        seen.add(key)
        if not path.is_dir():
            if not path.is_file():
                raise ValueError(f"not a regular file: {path}")
            yield name, path


def scan(root, expected=None):
    files = dict(paths(root))
    if expected is not None and files.keys() != expected.keys():
        raise ValueError(f"missing or extra files: {sorted(files.keys() ^ expected.keys())}")
    result = {}
    for name, path in files.items():
        stat = path.stat()
        sha = hashlib.sha256()
        # Steam's file checksums are SHA-1, used here only for content comparison.
        steam_sha = hashlib.sha1(usedforsecurity=False)
        with path.open("rb") as source:
            while chunk := source.read(1024 * 1024):
                sha.update(chunk)
                if expected is not None:
                    steam_sha.update(chunk)
        if expected is not None:
            # Steam uses twenty zero bytes for the empty files on this build.
            checksum = steam_sha.hexdigest() if stat.st_size else "0" * 40
            if (stat.st_size, checksum) != expected[name]:
                raise ValueError(f"depot mismatch: {name}")
        result[name] = dict(size=stat.st_size, sha256=sha.hexdigest(),
                            mtime_ns=stat.st_mtime_ns, mode=stat.st_mode)
    return result


def backup_and_check(roots, records, run):
    """Require CoW clones, not hardlinks or a silent full disk copy."""
    backup = run / "backup"
    backup.mkdir()
    with tempfile.TemporaryDirectory(dir=run) as scratch:
        for label, source in roots.items():
            clone = backup / label
            restored = Path(scratch) / label
            for src, dst in [(source, clone), (clone, restored)]:
                subprocess.run(["cp", "--reflink=always", "-a", "--", src, dst], check=True)
            if scan(restored) != records[label]:
                raise ValueError(f"scratch restore mismatch: {label}")


def check_work(work, steam):
    for root in [steam, Path(__file__).resolve().parents[1]]:
        if work.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"private workspace must be outside {root}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("steam", type=Path, help="Steam root containing steamapps, userdata and depotcache")
    parser.add_argument("work", type=Path, help="private workspace outside Steam and Git")
    parser.add_argument("--backup", action="store_true", help="also clone and restore to scratch on a CoW filesystem")
    args = parser.parse_args()
    steam = args.steam.resolve(strict=True)
    work = args.work.resolve()
    check_work(work, steam)
    apps = steam / "steamapps"
    acf = apps / "appmanifest_403640.acf"
    app = vdf.loads(acf.read_text())["AppState"]
    expected = expected_files(steam, app)
    compat = apps / "compatdata/403640"
    prefix = compat / "pfx/drive_c"
    roots = {
        "game": apps / "common/Dishonored2",
        "profile": prefix / "users/steamuser/Saved Games/Arkane Studios/Dishonored2",
    }
    for folder in sorted((steam / "userdata").glob("*/403640")):
        roots[f"cloud-{folder.parent.name}"] = folder
    for root in roots.values():
        if not root.resolve().is_relative_to(steam):
            raise ValueError(f"unexpected library layout: {root}")
    records = {label: scan(root, expected if label == "game" else None) for label, root in roots.items()}
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(), "build": BUILD, "depots": DEPOTS,
        "roots": {k: str(v) for k, v in roots.items()}, "files": records,
        "prefix_config": (compat / "config_info").read_text().splitlines()[:3],
        "prefix_sha256": {dll: hashlib.sha256((prefix / "windows/system32" / dll).read_bytes()).hexdigest()
                          for dll in ["dxgi.dll", "d3d11.dll"]},
        "scratch_restore": "unverified",
    }
    os.umask(0o077)
    work.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=f"baseline-{BUILD}-", dir=work))
    print(f"{len(expected)} files match cached depots; private run: {run}", flush=True)
    if args.backup:
        backup_and_check(roots, records, run)
        report["scratch_restore"] = "pass"
    (run / "baseline.json").write_text(json.dumps(report, indent=2) + "\n")
    print("scratch restore:", report["scratch_restore"])


if __name__ == "__main__":
    main()
