# Agent handoff — finish Phase 0

**Start here.** The next task is to fix and validate the motion recorder, not to modify Dishonored 2. Stock timing can proceed independently. The owner plays the routes and triggers captures; coordinate before launching the game or asking for repeats. No permission to patch the game, change the prefix, install software or push.

Read [AGENTS.md](../AGENTS.md), check `git status --short --branch` and review [implementation plan §0](implementation-plan.md#0-establish-a-reproducible-baseline), [feasibility](feasibility.md), [Phase 0 evidence](phase-0.md), [Proton run sheet](proton-baseline.md) and [validation](validation.md). Work on `develop`, commit small checkpoints, leave `main` alone. The last capture review was `8668667`. All work is local.

## What already works

- English Steam build **17576867**, Flatpak Steam 26.08, Proton Experimental, DXVK and Mesa RADV 26.2.8 verified at startup. RX 7800 XT 16 GB, Ryzen 7 9700X. Both outputs now run at ~240 Hz. Both capture attempts used **DP-1, 2560×1440, 240.001 Hz, scale 1, SDR, VRR off**. Ignore the historic 60 Hz DP-1 reading.
- All 202 installed files matched the cached depots. A private Btrfs reflink backup of the game, profile and app Cloud metadata restored successfully to scratch. The pinned offline `void-tool` built, the tutorial round-trip passed and all 219,315 master-selected entries were inventoried. **Reuse this evidence**; no need to rebuild or re-inventory unchanged assets. No mod installed. See [inventory results](phase-0.md#build-17576867-results) for exceptions and parallax leads.
- The owner confirms MangoHud is visible in-game and native 1440p Ultra. **No raw timing or route VRAM logs yet.** Check the 120 fps game cap explicitly: the first Steam overlay showed >120. Confirm adaptive resolution off, VSync off, no frame generation, fixed FOV, AA/sharpness, HUD and camera blur. Do not change them between repeats.

## Private workspace (never stage in Git)

```bash
work=$HOME/.local/share/d2-phase0
original=$work/baseline-17576867-f05cxp5e
shots=$work/captures
steam=$HOME/.var/app/com.valvesoftware.Steam/data/Steam
logs=$HOME/.var/app/com.valvesoftware.Steam/data/d2-phase0
"$work/venv/bin/python" -m pytest -q  # 22 passed at handoff
```

`$original` contains `baseline.json`, `backup/`, `entries.jsonl`, `summary.json`, `host.json` and `stock/` (including unverified scene templates). `$work/enhanced` holds the pinned CLI source; use `$work/target` for Cargo builds. Host `python3` has Pillow and NumPy for analysis. Check free space before raw video trials; ~93 GiB free at handoff.

**The original backup predates the new saves. Do not restore it over current progress.** At handoff the game was closed, the profile contained four non-boat *Edge of the World* checkpoint metadata matches, and the config hash differed from the original. Ask which manual saves produced the views. After exit and Cloud sync, use the [backup recipe](phase-0.md#private-file-baseline-and-restore-rehearsal) to create a **new** verified run directory. Keep the original inventory and backup. Populate new private [scene manifests](stock-scene.json) with current save/config hashes, chaos state, settings, poses, masks and movement cues. Don't use old `host.json` or the original scene hashes as current observations.

## 1. Diagnose capture throughput before another full run

- Raw evidence: `$shots/{harbour,street}-{stills,motion}-<UTC>/`. The `20261223T182…` attempts have the Steam counter; use only for diagnostics. The `20261223T183…` retry has clean RGB PNG pairs 12 s apart. Keep those. Harbour distant landmarks align; nearby foreground shifts 2–3 px. Street alignment improved but some estimates still exceed one pixel. These are **fresh versus settled**, not three independent settled reloads.
- Both attempts failed motion cadence. In the retry, the nominal 5 s FFV1 `bgr0` harbour clip had **37 frames ending at 2.880 s**, street **44 ending at 3.312 s**. After ~16 fast frames, gaps grew to ~115–135 ms. The views were largely stationary. This measures recorder behaviour, **not gameplay FPS**. Inspect actual frame timestamps, not nominal `r_frame_rate`.
- Start with `tools/capture.py:motion`. Isolate capture vs encoding vs writing. Benchmark synthetic 1440p RGB first. Investigate FFV1 threading/slices or a faster lossless RGB path. Hardware acceleration is a lead, not a verified solution: a host FFmpeg `h264_vaapi` probe returned **no usable encoding profile**. Ordinary desktop recording uses software OpenH264, not a lossless benchmark substitute. Don't silently switch to lossy/chroma-subsampled video or manufacture frames with forced CFR.
- Add a cadence/coverage check so exit code zero alone isn't success. Preserve focus and privacy guards. Ask for **one** short moving probe first; verify decode, pixel format, duration, frame count, timestamp gaps, duplicates and motion before repeating both routes. Keep raw media private; commit tests and aggregate findings only.

## 2. Collect stock references and timings separately

[Session shortcuts](proton-baseline.md#temporary-hyprland-shortcuts) were active at handoff. Re-arm with `python3 tools/benchmark_keys.py on` after Hyprland reload/login; `off` removes them. The permanent desktop shortcuts in `~/.config/hypr/hyprland.lua` and `~/.local/bin/hypr-capture` are separate. **Super+F8 is not a benchmark key.**

1. **Images:** clear launch options and disable Steam FPS counter. The tested `+com_showLoadingScreen 0` is for convenience only, not stock references. Super+F1/F3 = harbour/street still pairs; stay still for 13 s. Super+F2/F4 = separate five-second motion probes; actually pan across the harbour or approach the street paving. Use the same fixed saves and at least three independent stock repeats per route. Score matched settled controls and A/A noise before any A/B. Include the AA-off diagnostic if supported.
2. **Timing:** no screenshots or video. Resample idle VRAM with the game closed (`tools/vram.py /sys/class/drm/card1 --seconds 10`, redirect to a private file after confirming card number). Use the [MangoHud logging options](proton-baseline.md#measurement-setup) with `realpath "$logs"` substituted for the folder. For each warmed run press Super+F6 (80 s device-wide VRAM), then **Left Shift+F2** within 10 s (separate 62 s raw log). Play the same 60 s route after a 1 s lead-in. Verify one CSV before requesting all repeats. Match VRAM timestamps to the route; don't report the whole 80 s as route-only.
3. Run `python3 tools/timings.py` on each route's three raw CSVs together. Investigate invalid logs rather than trimming stalls. Report rolling minimum, p99, misses, worst run and VRAM per [acceptance criteria](validation.md#performance-and-release-decision), plus a separate paced 60 fps check. No performance claim yet.

**Phase 1 remains gated.** Ask the owner before asset changes. Once Phase 0 is accepted, start with one reversible filtering or menu setting test, not a global texture batch or Windows injector.
