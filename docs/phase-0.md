# Phase 0 — Steam build 17576867 (English, AppID 403640)

**Offline audit, startup checks and a gameplay capture smoke test complete. No accepted gameplay reference or permission to patch.** Keep the game closed and Steam Cloud idle during inventory. Do not run Steam's repair, launch the game, set launch options, modify a prefix or install a tool in the game directory as part of this procedure. Use a fresh private workspace for each baseline. Only aggregate results belong in Git.

## Workstation evidence

- Flatpak Steam 1.0.0.87, system install, Freedesktop 26.08. The library in `steamapps/libraryfolders.vdf` here is the default below. `appmanifest_403640.acf` reported StateFlags 4 and 45,263,695,341 staged bytes. There was an existing prefix, graphics config and save data. No per-game `LaunchOptions` observed in the local Steam app stanza. Recheck in Properties before testing.
- Prefix `compatdata/403640/config_info` points to Proton Experimental (`version`: `1797844437 experimental-11.0-20261221-x86_64`, prefix 11.0-100). The 64-bit `d3d11.dll` and `dxgi.dll` in the prefix matched that Proton's `files/lib/wine/dxvk/x86_64-windows/` byte-for-byte by SHA-256. Both contain `v3.2.1-11-g104cf5c72298db7`. This identifies **installed files**, not what the game loaded.
- Ryzen 7 9700X, tuned `throughput-performance`, kernel 7.3.8-300.fc45.x86_64. `vulkaninfo --summary`: RX 7800 XT, RADV NAVI32, Mesa 26.2.8. AMDGPU card1 reports 17,163,091,968 bytes VRAM. Flatpak GL.default 26.08 also lists 26.2.8. See [stock startup](#stock-startup) for the actual mapped driver and display.
- **Current** Hyprland 0.57.2 after display configuration change: DP-1 at 2560×1440 240.001 Hz, DP-2 at 2560×1440 239.765 Hz, scale 1, sRGB, VRR off on both. Pin one output per comparison. `grim` 1.5.0, `wf-recorder` 0.6.0-587a357, FFmpeg 9.0.3 and `amdgpu_top` 0.11.5 present. MangoHud 0.8.4 (system Flatpak layer 26.08) is installed. Both Vulkan layer manifests and libraries were visible inside the restarted Steam sandbox and the private log directory was writable. The operator confirms MangoHud is visible in-game and native 1440p Ultra. Raw logging and route performance are still unverified.
- Existing config reports 2560×1440, `r_fullscreen=2`, FOV 90, `r_skipCameraMotionBlur=1`, AA preset 2, texture/view/model/ocean/shadow presets 5 and render-quality preset 6. The operator's confirmation is separate from these values. Record AA mode/sharpness, adaptive resolution, frame cap, VSync and HUD state from the menu, not preset numbers.

## Stock startup

After the read-only audit, launched once through `steam://rungameid/403640` without added launch options. Steam's shader replay took about 62 seconds before process creation (Steam `shader_log.txt`); **not gameplay or a cold-start benchmark**. No input automation, settings changes or patches.

- Steam's process log identified Proton Experimental. The game's file mappings included the prefix `d3d11.dll` and `dxgi.dll` with the verified DXVK hashes above, plus RADV. The mapped `libvulkan_radeon.so` contained Mesa 26.2.8 and matched **GL.default 26.08-extra**, not plain 26.08, by SHA-256. The game's active `amdgpu` render node was `renderD128`, PCI `0000:03:00.0` (card1, `1002:747e`, RX 7800 XT).
- Hyprland reported a fullscreen XWayland game window at 2560×1440 on **DP-1, 59.951 Hz**. This says nothing about internal render scale. This was **before** the refresh-rate fix; do not mix this launch with post-fix measurements. Device-wide VRAM median before launch was 1,690,427,392 bytes over 21 samples (~5 s); repeat idle sampling for the real benchmarks.
- The session ended before the focused-game check for capture. No image was taken. On exit all 202 game files, 48 profile files and one local Cloud metadata file still matched the private SHA-256s. Only two profile and one Cloud file modification times changed. Both prefix DLL hashes were unchanged. No restore applied.
- Existing checkpoint metadata includes the boat, not a verified street or harbour starting pose. Select fixed saves manually. Use the private Flatpak `data/d2-phase0` directory for the first actual MangoHud log.

## Intro skip on Proton

[Steam community report](https://steamcommunity.com/app/403640/discussions/0/152390014795535135/) **verified for startup** on this build. With the game closed, dispatched once with `flatpak run com.valvesoftware.Steam -applaunch 403640 +com_showLoadingScreen 0`. No saved Steam options changed. See [quick launch](proton-baseline.md#optional-quick-launch) for the per-game equivalent.

- Confirmed the argument in the game process. Watched the original `base/video/{legal,warning,arkbeth,void}.bk2` files with Linux inotify `IN_OPEN` before launch through 34 seconds after process detection. Positive control succeeded; zero opens during the test. No video was renamed, replaced or removed. After exit SHA-256s for all 202 game files, 48 profile files and the Cloud metadata file still matched the baseline.
- A focused, fullscreen, single-output PNG showed the title screen 13.3 s after first detecting the process on DP-1 at 240.001 Hz. This is an observation, **not** a measured time saving or proof of menu interactivity. An FPS counter was visible, so it is not a clean reference. Steam's overlay was mapped; MangoHud was not enabled for this check.
- The setting controls loading screens, not just logos ([CVar list](https://github.com/LordRadai/Dishonored2-Debug/blob/ed1a72be2cec4ae5542524b72da8680b7280c09e/cvars.md#com_showloadingscreen), [Enhanced E065](https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/b5bc77809969bf0cf6303c52c38b0e19f4b3ceea/docs/STATUS.md#L118)). Effects on map transitions were not tested. Omit for stock references. This does not skip Steam shader processing.

## Gameplay capture smoke test — not a baseline

All four visual hotkeys produced the expected files on DP-1 at 2560×1440, 240.001 Hz. Both RGB PNG pairs decoded and were taken 12.00 s apart. The Steam FPS counter is visible. Harbour skyline landmarks aligned in spot checks; the street pair showed several pixels of shift on static features. Reload and keep the pose fixed through the settled capture. Recheck the 120 fps game limit before timing; the overlay displayed values above 120.

Both FFV1 `bgr0` clips decoded but **failed cadence**. The last frame timestamps were 2.758 s (harbour, 36 frames) and 2.949 s (street, 39 frames) despite five-second recorder windows. After the initial burst, frame gaps were typically 120–140 ms. These are capture timestamps, **not game frame times**. Diagnose recording throughput and verify a short probe before repeating the motion series. No VRAM hotkey log accompanied this set.

### Second capture check

The retry removed the FPS overlay. All four 2560×1440 RGB PNGs decoded with the expected 12 s pair interval. Keep them for inspection, **not** as an accepted A/A set. Within the harbour pair the far roof, poster and windows aligned at integer precision; the near post and cleat shifted ~3 px vertically. Use distant architecture as controls and avoid treating the moving foreground as static. Street landmarks were much closer than on the first attempt; local normalized cross-correlation with subpixel peak estimates still suggested ~1.1–1.3 px displacement in some patches, borderline for the one-pixel gate. These are exploratory fresh-versus-settled comparisons, not three settled reloads.

Both retry clips decoded but again failed cadence: harbour 37 frames through 2.880 s (median gap 130 ms); street 44 through 3.312 s (115 ms). Both showed largely stationary viewpoints. Fix and retest the recording path before collecting route motion; then include a slow harbour pan and a street approach. No gameplay frame-time inference from these clips.

## Pinned offline tool check

[Enhanced v0.2.0](https://github.com/LeagueRaINi/dishonored-2-enhanced/tree/b5bc77809969bf0cf6303c52c38b0e19f4b3ceea) is MIT OR Apache-2.0. Build only its offline crates; the Windows injector is neither required nor tested. The local EXE, master and four master-selected patch index SHA-256s match [the published identities](https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/b5bc77809969bf0cf6303c52c38b0e19f4b3ceea/docs/formats/archives.md#identity). This is **not** evidence of runtime hook compatibility with DXVK. Wine 11.23 Staging is available; no host `dotnet` on PATH. Void Explorer/Installer were not installed or tested. Keep them out of the game prefix; check their permissions before any future staging tests.

Reproduce from Bash on this Fedora layout (adjust library and `/lib64` layout if needed). The external reader only sees the game `base` **read-only**, not the prefix, saves or Steam client. No asset export or installation command is needed.

```bash
set -euo pipefail
umask 077
work=$HOME/.local/share/d2-phase0
steam=$HOME/.var/app/com.valvesoftware.Steam/data/Steam
game=$steam/steamapps/common/Dishonored2
mkdir -p "$work"
git clone --branch v0.2.0 --depth 1 https://github.com/LeagueRaINi/dishonored-2-enhanced.git "$work/enhanced"
(
  cd "$work/enhanced"
  test "$(git rev-parse HEAD)" = b5bc77809969bf0cf6303c52c38b0e19f4b3ceea
  cargo build --locked --release -p void-tool
  cargo test --locked --release -p void-res -p void-formats -p void-tool
  sha256sum Cargo.lock target/release/void-tool $(command -v grim wf-recorder amdgpu_top ffmpeg bwrap) > "$work/tool-hashes.txt"
)
tool() {
  bwrap --unshare-all --die-with-parent --clearenv --ro-bind /usr /usr --symlink usr/lib64 /lib64 \
    --ro-bind "$game/base" /game/base --ro-bind "$work/enhanced/target/release/void-tool" /tool \
    -- /tool --game /game "$@"
}
tool info > "$work/info.txt"
tool list > "$work/list.tsv"
tool texmod roundtrip > "$work/roundtrip.txt"
tool materials --bwm maps/campaign/tutorial/tutorial_p/tutorial_p.bwm --mips > "$work/materials.txt"
```

- Rust/Cargo 1.98.1, 77 upstream unit tests passed. SHA-256 `4e5208778188d0ce8f6d4045a30a8e3e43883d072e0eb89a5e834da12c3e09a5` (lockfile), `dce1e3553201411833e2b9225193f900c6179172b794977fc5cc743532760648` (local CLI; builds can differ).
- `info`: zero unresolvable locations. The tutorial `texmod roundtrip` compared 1,491 bases and 2,231 streamed parts byte-identically in memory (3,198,049,226 bytes, 0 failures). `materials --mips`: 323 world materials, 1,275 images, 0 failures. This narrower set is **not** all tutorial dependencies. Neither test proves DDS export fidelity, load priority or delivery of a new mip.

## Private file baseline and restore rehearsal

From the repo root, with `$work` and `$steam` as above. Use Python 3.11+ (tested 3.15.2). The `bwrap` invocation makes only the private workspace writable on the host filesystem. The optional `--backup` requires GNU `cp` and same-filesystem reflinks (Btrfs here); omit for audit only. No fallback to hardlinks or a full disk copy. Budget for future CoW growth; this is **not** independent protection against disk failure.

```bash
python3 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install -r requirements-dev.txt
"$work/venv/bin/python" -m pytest -q
bwrap --ro-bind / / --dev /dev --bind "$work" "$work" --unshare-net -- \
  "$work/venv/bin/python" -B tools/baseline.py "$steam" "$work" --backup
```

`tools/baseline.py` targets this layout only. It checks AppState and the four pinned cleartext depot cache files, matches case-preserved paths, lengths and Steam file checksums, and records private SHA-256s. The pins identify this local baseline, **not** authoritative signature verification. Stop on any unknown build, changed cache, case collision, symlink, extra, missing or different game file. Investigate rather than updating pins blindly. No write path to Steam is implemented.

- **Observed:** 202/202 installed files matched the cached depots, including the EXE and all 29 indexes, 28 `.resources` and one `.sharedrsc`. No extra files, proxies or mod patches detected in the installation. This does not exclude external overrides.
- A new `baseline-17576867-*/baseline.json` records roots, file lists, hashes, modes, modification times, prefix evidence and restore result. `backup/` contains the complete game including existing patches, the game's Saved Games subtree (48 files including config, profile and 17 checkpoint slots) and app-specific local Cloud metadata (one file). Keep all of this private. No global Steam config, whole prefix or remote Cloud state backed up.
- **Scratch restore passed:** cloned backup → fresh temporary tree → rehashed and compared all 251 files, including sizes, modes and modification times. Scratch deleted; backup retained. This is a file-level rehearsal, not an in-place rollback or gameplay verification. A partial directory without a completed JSON report is not a valid baseline. Recheck after any Steam, save or settings change, before contemplating a patch.

## Resource inventory

Use the **verified private backup** as input. The CLI above provides a cross-check (`tool list`), but omits logical IDs and offsets. `tools/void-inventory/` is a small stdout-only adapter to the same pinned Rust readers. No runtime code, Windows tools, modifications to the upstream checkout or game writes. Run from the repo root in the same Bash session:

```bash
run=$work/baseline-17576867-REPLACE_ME  # exact directory printed by baseline.py
test -f "$run/baseline.json"
export CARGO_TARGET_DIR=$work/target
(
  cd tools/void-inventory
  cargo test --release --locked
  cargo build --release --locked
  sha256sum Cargo.lock "$CARGO_TARGET_DIR/release/void-inventory" > "$run/inventory-tool.sha256"
)
bwrap --unshare-all --die-with-parent --clearenv --ro-bind /usr /usr --symlink usr/lib64 /lib64 \
  --ro-bind "$run/backup/game/base" /game/base --ro-bind "$CARGO_TARGET_DIR/release/void-inventory" /inventory \
  -- /inventory /game > "$run/entries.jsonl"
python3 tools/summarize.py "$run" > "$run/summary.json"
sha256sum "$run/entries.jsonl" "$run/summary.json"
```

The private JSONL has a header for each master-selected catalog (name, SHA-256, count), followed by one row per entry in index order. Keep build + catalog + kind + logical ID + path + decoded payload SHA-256 together, never merge by name. `source` is the original source name; `name` is the indexed path. `location` and `offset` locate the packed payload. Map ID lists are **catalog-local**. BIM base records include stored vs full dimensions, raw format fields, flags, split and `[local level, face, width, height, pixel hash]` tuples. Each separate `_mipN` is checked against its own base and ID, not another group's image. Material slots are reader heuristics, not verified shader semantics. Preserve `review` rows and unknown formats; no replacement is approved by this scan.

### Build 17576867 results

All 219,315 entries across 530 kinds read and hashed (including decompression where required). No missing or extra split parts by catalog, ID and exact path. Counts include repeated resources; master-selected indexes only, not a sum of all historical patch generations. The inferred precedence still needs a game test.

| Catalog | Entries | Base images | Of which split | Streamed parts | Materials |
| --- | ---: | ---: | ---: | ---: | ---: |
| game1_patch | 48,583 | 5,097 | 3,109 | 6,024 | 2,260 |
| game2_patch | 85,888 | 7,327 | 4,316 | 8,868 | 3,058 |
| game3_patch | 84,844 | 6,940 | 4,027 | 8,444 | 2,856 |
| game4_patch | 0 | 0 | 0 | 0 | 0 |
| **Total** | **219,315** | **19,364** | **11,452** | **23,336** | **8,174** |

- 14,885 distinct image base paths; 6,191 material paths. Among nonempty `(kind, casefolded slash-normalized path)` keys, 24,886 occurred multiple times; none had different spellings or decoded SHA-256s. 46 keys repeated within a catalog (all `iggyFile`). This is not a guarantee of equivalent use or residency. 28 unnamed zero-length rows are not lookup candidates, including 14 additional image entries.
- Formats: 6,494 BC4 UNORM, 6,038 BC7 sRGB, 3,256 BC5 SNORM, 2,894 BC6H UF16 and 116 other recognized bases. **Review:** 566 unknown format/numeric pairs by occurrence (539 are `[16,5]`); no format-specific block validation for these. The 14 unnamed images and 16 non-UTF-8 material entries are explicit parse exceptions. No parallax or height keyword in those 16. Do not auto-convert them.
- 38 map dependency lists. Local ID joins left one unresolved ID each in common, tutorial and Dunwall tower; do not guess another group's ID. Both *Edge of the World* chaos variants are in game2 with **zero** unresolved local IDs: low 15,774 distinct IDs (3,113 images, 1,261 materials), high 15,826 (3,113 images, 1,264 materials). The boat is a separate list. Map membership does **not** imply visible street coverage.
- **Native parallax lead:** 48 material entries mention `useParallaxMapping`; 41 have parsed option `1` and a direct `heightMap` resolving to one BC4 UNORM base in the same catalog (36 distinct material paths, 19 height paths). Of those 41, 40 use `arkDecal`. The sole `arkDefault` reference is in Dunwall tower, not the pilot. Both pilot chaos lists reference four enabled decals each, not an opaque masonry example. Study the existing `arkDefault` binding before considering any parameter experiment. No demonstration yet of an available pilot shader, displacement, or mod compatibility.

Local SHA-256 of `entries.jsonl`: `b59eafc5d2051fa6845e6b9f53798d81935c911f7dbd22c2d751336b895c0f27`. Keep the JSONL and per-map report **outside Git**. The summarizer checks catalog hashes against the baseline, header order and row counts and reports exceptions; it is not an install gate.

## Verification checkpoint

- The backup inventory agreed row-for-row with `void-tool list` on the live installation for group, kind, name, size, packed size, location, flags and source. Both use the same reader implementation, **not** independent format validation. Regenerating the summary from JSONL produced identical bytes.
- A final read-only rescan of all 251 original files matched pre-inventory SHA-256s, sizes, modes and modification times. The two prefix DXVK DLL hashes also remained unchanged.
- Project checks: 22 pytest cases, one Rust adapter test, `cargo fmt --check` and `cargo clippy --release --locked --all-targets -- -D warnings`. Tests use synthetic data; no Steam or GPU required.

## Restrictions and next gate

Checked the [Steam EULA](https://store.steampowered.com/eula/403640_eula_0?l=english). Terms vary by region; e.g. the Americas text limits copying to backup/archival purposes and restricts modification, reverse engineering and redistribution. An open-source reader does not grant rights to game content. Keep this to local read-only inventory and backup. Resolve applicable terms/permissions before further work involving modification or distribution; no models used.

Private [stock A/A run sheets](proton-baseline.md#stock-aa-run-sheet-operator-not-yet-run) are staged for street and harbour, both **unverified**. After the monitor fix and Steam restart, a 10 s game-closed card1 sample measured median and peak device VRAM of 1,560,309,760 bytes (9.1%). This is not game usage; take another idle sample before timing. `tools/timings.py` was exercised on synthetic logs only. FFmpeg encoded a synthetic `testsrc=size=2560x1440:rate=60:duration=1` as FFV1 `bgr0` in Matroska: 60 frames, 16–17 ms timestamp steps, identical RGB24 SHA-256 before/after decoding. This tests the codec, **not** compositor capture, recorder throughput or game performance.

Follow the [first-launch checklist](proton-baseline.md) and [validation plan](validation.md#repeatable-game-runs) with the operator before accepting stock references. Still unverified: DXVK HUD confirmation, save/reload, remaining menu settings, cold/settled and AA-off views, A/A noise floor, gameplay frame times and route VRAM.
