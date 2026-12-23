# Steam / Proton baseline

**Target:** Dishonored 2 ([Steam AppID 403640](https://store.steampowered.com/app/403640/Dishonored_2/)), Linux, RX 7800 XT 16 GB, 2560×1440 at native render scale. Protect **60 fps minimum** before adding effects. Evaluate 90 and 120 fps as stretch targets, not requirements.

Host preflight found a Ryzen 7 9700X, AMD RADV, Flatpak Steam and Hyprland/Wayland. After the Hyprland fix both displays are 1440p at scale 1 and ~240 Hz. Pin one output (DP-1 was used for the post-fix startup test) and do not mix outputs within comparisons. Recheck the output and driver **inside the game**. The host Vulkan driver and Flatpak runtime may differ.

[Phase 0 offline evidence and private backup](phase-0.md) · [Stock scene template](stock-scene.json)

## First launch after download

1. Start with Steam's default [Proton](https://github.com/ValveSoftware/Proton#runtime-config-options), empty launch options and no mods. Reach gameplay, save, exit and reload. Record the Steam build ID, resolved Proton version and library location (Properties → Installed Files → Browse). Don't replace Steam's bundled DXVK or change prefixes between comparisons.
2. For **one diagnostic launch**, set Steam launch options to:

   ```text
   DXVK_HUD=devinfo,version,api,compiler,fps,frametimes %command%
   ```

   Confirm the RX 7800 XT and [DXVK](https://github.com/doitsujin/dxvk#hud) version. Record first-run shader activity separately. Warm up the route until compilation settles, then remove the HUD. No diagnostic overlays in reference images.
3. Set native 2560×1440, Ultra, adaptive resolution off, fixed AA/sharpness and FOV, camera motion blur off. Use the **in-game 120 fps limit** and VSync off for headroom tests, with no additional limiter. Keep compositor, VRR and display settings identical. If the game is still capped near 60, resolve that before estimating spare performance. [Bethesda's PC 1.2 notes](https://store.steampowered.com/news/posts/?appids=403640&enddate=1479764843&feed=steam_community_announcements) cite physics issues above 120; don't unlock it.
4. Use the first playable area for an initial capture and logging check. Later make local saves on a long *Edge of the World* street and at the harbour. No need to reach Karnaca to start inventory or instrumentation. Follow the [test protocol](validation.md#repeatable-game-runs) before any edits.

## Optional quick launch

For faster iteration only, set **Dishonored 2 → Properties → General → Launch Options** to `+com_showLoadingScreen 0`. If using a wrapper, put the argument **after** `%command%`, e.g. `MANGOHUD=1 %command% +com_showLoadingScreen 0` for a quick overlay check. Remove the argument to undo it. The [tested one-shot launch](phase-0.md#intro-skip-on-proton) skipped all four startup videos without modifying game files. This may also hide map loading screens; omit it for stock measurements and load/streaming comparisons. Leave Steam shader processing alone.

## Measurement setup

For the **system** Steam installation verified here, use `flatpak install --system flathub org.freedesktop.Platform.VulkanLayer.MangoHud//26.08` and fully exit and restart Steam. Recheck the runtime branch first if Steam has updated. Installation alone does not enable logging.

- **Timings:** use the [MangoHud Flatpak layer](https://github.com/flightlessmango/MangoHud#flatpak) matching `flatpak info --show-runtime com.valvesoftware.Steam` (26.08 at preflight). A host-only package is insufficient. The matching `org.freedesktop.Platform.VulkanLayer.MangoHud` 0.8.4 extension is installed and visible in Steam's sandbox. Enable it per game, not globally.
- Create a private, writable log directory under Steam's Flatpak data directory (`mkdir -m 700 -p "$HOME/.var/app/com.valvesoftware.Steam/data/d2-phase0"`). Use `realpath` to obtain the absolute path. In the following **template**, replace `ABSOLUTE_PATH` with the actual absolute path visible inside Steam, without spaces. Check a short recording before the benchmark. [Logging](https://github.com/flightlessmango/MangoHud#fps-logging) defaults to Left Shift + F2; verify the hotkey and that a raw CSV appears.

  ```text
  MANGOHUD=1 MANGOHUD_CONFIG=log_interval=0,log_duration=62,output_folder=ABSOLUTE_PATH %command%
  ```

- **Images:** use `grim -o OUTPUT shot.png` for single-output PNGs and [wf-recorder](https://github.com/ammen99/wf-recorder) for motion. Both were present on the host. Verify lossless RGB encoding, output size, cadence and no dropped frames before scoring clips. Record only the game output. Do not record video during performance measurements.
- **Storage:** find the actual library, not just the default Flatpak path. Associate `steamapps/appmanifest_403640.acf` and `steamapps/compatdata/403640/pfx/` with the tested install. Preserve original filename case and detect case collisions when comparing Windows resource names on Linux. Keep backups and generated files out of the game, prefix and repository.

## Temporary Hyprland shortcuts

From a trusted checkout on Hyprland 0.57 (Lua), run `python3 tools/benchmark_keys.py on`. This uses `hyprctl eval`, **not** a config file edit. Re-arm after a config reload or login. Run `python3 tools/benchmark_keys.py off` to remove only these bindings. Leave the desktop recorder off. Keys are reserved session-wide while armed; capture requires the focused fullscreen game. Results go under `~/.local/share/d2-phase0/captures/`.

| Shortcut | Separate pass | Action |
| --- | --- | --- |
| Super+F1 / Super+F3 | Harbour / street stills | Press when gameplay returns. Stay still for 13 s for the fresh and settled PNGs. |
| Super+F2 / Super+F4 | Harbour / street motion | On a separate reload, start moving as you press; five-second lossless clip. |
| Super+F6 | Timing only | Start 80 s device-wide VRAM logging. Start MangoHud logging separately with **Left Shift+F2** within 10 s. |

Clear Steam launch options and turn off the Steam FPS counter for images. Use only the logging launch options above for timing. The shortcuts share a lock: wait for completion, let the notification disappear, then start the next run. Super+F6 does not measure frame times or initiate MangoHud. Match its UTC-stamped CSV to the corresponding raw log and route; do not interpret an untrimmed peak as route-only usage.

## Stock A/A run sheet (operator, not yet run)

Do **not** start this during a read-only audit: ordinary gameplay can write saves and settings. First complete the diagnostic launch above and remove its HUD. Use a new private folder per route under the verified baseline (`stock/street`, `stock/harbour`). Copy [stock-scene.json](stock-scene.json) to each as `scene.json`, with `A1`, `A2`, `A3` subdirectories. The defaults are targets, not observations. Hash the actual config and `checkpoint.dat` after exiting and syncing; refresh the baseline if it changed. Identify chaos variant, landmarks, masks, dynamic exclusions, settle time and movement cues **before** the three repeats. Keep cold load and diagnostic AA-off runs separate.

1. **Street:** front-on wall anchor and an unchanged distant control; reload, turn toward the paving and walk the same oblique approach and retreat. **Harbour:** fixed skyline and railing anchors, slow pan over the waterline and return. Pin identical start/end cues and 60 s action timelines to the selected saves. Don't treat animated waves as static controls.
2. **Images only:** confirm the chosen output is entirely the game, 1440p SDR, scale 1. Disable the Steam FPS counter and any diagnostic overlays. For each repeat take separate fresh and settled PNGs, then reload for motion. Example commands below assume `$repeat` points to that private repeat directory; stop recording with Ctrl+C. Inspect for black frames, overlays, dropped/duplicated frames, actual cadence and pose drift. Short test first: 240 Hz lossless capture may not keep up. Never force constant framerate to conceal gaps.

   On this Hyprland workstation `tools/capture.py` can instead take a pair 12 seconds apart or a separate five-second FFV1 probe. Trigger `stills` **as gameplay returns** after each manual reload, without moving for 13 seconds. Reload again for `motion`, trigger at the start of the move, then keep the game focused. For a terminal trigger, `--delay 5` gives five seconds to return to the game; note the actual load-to-trigger delay. Never run during timings. Only trigger on a clear game output: checks for fullscreen, focus, output and known launch overrides cannot detect every overlay or transient. Compare the private `~/.local/share/d2-phase0/captures/<route>-<mode>-<UTC>/` outputs before associating them with A1–A3. No image quality, alignment or clip cadence is approved automatically.

   ```bash
   python3 tools/capture.py harbour stills --delay 5  # or street; omit delay on a direct trigger
   python3 tools/capture.py harbour motion --delay 5  # separate reload
   ```

   Manual equivalents for other setups:

   ```bash
   output=DP-1  # confirm with hyprctl monitors and clients before capturing
   grim -o "$output" -s 1 "$repeat/settled.png"
   wf-recorder -o "$output" -D -c ffv1 -x bgr0 -f "$repeat/motion.mkv"
   ffprobe -v error -select_streams v:0 -show_entries stream=width,height,pix_fmt,codec_name:frame=pts_time "$repeat/motion.mkv"
   ```

3. **Timing only:** relaunch with only the verified per-game logging configuration. Warm up, trigger the raw log and allow a second lead-in before the timed route. Continue through the end guard. Use **62 seconds of logging** for `(1,61]` seconds of gameplay because [upstream 0.8.4](https://github.com/flightlessmango/MangoHud/blob/992103e4fb744897826de04ea00a2f71e7018214/src/logging.cpp#L315-L331) can skip initial samples while waiting for hardware data. Check the [per-frame path](https://github.com/flightlessmango/MangoHud/blob/992103e4fb744897826de04ea00a2f71e7018214/src/overlay.cpp#L301-L306) against the installed layer. Record idle and route device-wide VRAM from the correct card's `mem_info_vram_used` with timestamps, separately from video. Keep a raw CSV in each repeat directory and list evidence paths in the scene manifest.

   From the repository, sample before launching and again for each repeat. Start the second sampler just before the logging hotkey; its duration includes extra setup time. Keep the idle file separate. `tools/vram.py` checks the driver and PCI IDs, samples at about 4 Hz and records Unix and monotonic elapsed timestamps. Confirm the card number matches the active render device first. Its reported peak covers the **entire sample window**, not necessarily the route. A low sampled peak cannot exclude short spikes or eviction.

   ```bash
   umask 077
   python3 tools/vram.py /sys/class/drm/card1 --seconds 10 > "$route/idle.csv"
   # For each repeat (separate terminal, no capture):
   python3 tools/vram.py /sys/class/drm/card1 --seconds 80 > "$repeat/vram.csv"
   # After all three logs have been collected:
   python3 tools/timings.py "$route"/A{1,2,3}/raw.csv > "$route/timings.json"
   ```

   `tools/timings.py` expects 0.8.4-style `frametime` (ms) and `elapsed` (ns), not summary logs. It rejects invalid coverage, non-monotonic times, individual timestamp/interval disagreement over 2 ms or total disagreement over 0.1%. These are conservative initial screens, **not** proof of per-frame capture. Investigate errors instead of trimming. Counts use every rolling `(s, s+1s]` within the route; nearest-rank latencies include intervals crossing either boundary. The timing flag checks the [floor and individual misses](validation.md#performance-and-release-decision) only, not repeatability, VRAM, image quality or monitor presentation.

4. Score repeatability per [validation](validation.md#repeatable-game-runs). Reject landmark drift >1 pixel, record the worst pairwise p99 static luminance noise per control and keep the route unverified until all checks and separate 60 fps paced play are complete. No A/B if A/A fails.

If stock misses 60, first separate cold shader compilation from persistent stalls. Compare a **diagnostic-only** lower resolution on the same route: a large gain suggests GPU pressure; little change suggests checking frame caps, CPU work or streaming. Retest at native 1440p before approving anything.
