# Steam / Proton baseline

**Target:** Dishonored 2 ([Steam AppID 403640](https://store.steampowered.com/app/403640/Dishonored_2/)), Linux, RX 7800 XT 16 GB, 2560×1440 at native render scale. Protect **60 fps minimum** before adding effects. Evaluate 90 and 120 fps as stretch targets, not requirements.

Host preflight found a Ryzen 7 9700X, AMD RADV, Flatpak Steam and Hyprland/Wayland. Both displays are 1440p at scale 1; use the ~240 Hz output for headroom measurements, not the ~60 Hz one. Recheck the output and driver **inside the game**. The host Vulkan driver and Flatpak runtime may differ.

## First launch after download

1. Start with Steam's default [Proton](https://github.com/ValveSoftware/Proton#runtime-config-options), empty launch options and no mods. Reach gameplay, save, exit and reload. Record the Steam build ID, resolved Proton version and library location (Properties → Installed Files → Browse). Don't replace Steam's bundled DXVK or change prefixes between comparisons.
2. For **one diagnostic launch**, set Steam launch options to:

   ```text
   DXVK_HUD=devinfo,version,api,compiler,fps,frametimes %command%
   ```

   Confirm the RX 7800 XT and [DXVK](https://github.com/doitsujin/dxvk#hud) version. Record first-run shader activity separately. Warm up the route until compilation settles, then remove the HUD. No diagnostic overlays in reference images.
3. Set native 2560×1440, Ultra, adaptive resolution off, fixed AA/sharpness and FOV, camera motion blur off. Use the **in-game 120 fps limit** and VSync off for headroom tests, with no additional limiter. Keep compositor, VRR and display settings identical. If the game is still capped near 60, resolve that before estimating spare performance. [Bethesda's PC 1.2 notes](https://store.steampowered.com/news/posts/?appids=403640&enddate=1479764843&feed=steam_community_announcements) cite physics issues above 120; don't unlock it.
4. Use the first playable area for an initial capture and logging check. Later make local saves on a long *Edge of the World* street and at the harbour. No need to reach Karnaca to start inventory or instrumentation. Follow the [test protocol](validation.md#repeatable-game-runs) before any edits.

## Measurement setup (planned, not installed by this project)

- **Timings:** use the [MangoHud Flatpak layer](https://github.com/flightlessmango/MangoHud#flatpak) matching `flatpak info --show-runtime com.valvesoftware.Steam` (26.08 at preflight). A host-only package is insufficient. The matching `org.freedesktop.Platform.VulkanLayer.MangoHud` extension was in the Flathub catalog, not installed. Enable it per game, not globally.
- Create a private, writable log directory under Steam's Flatpak data directory. In the following **template**, replace `ABSOLUTE_PATH` with the actual absolute path visible inside Steam, without spaces. Check a short recording before the benchmark. [Logging](https://github.com/flightlessmango/MangoHud#fps-logging) defaults to Left Shift + F2; verify the hotkey and that a raw CSV appears.

  ```text
  MANGOHUD=1 MANGOHUD_CONFIG=log_interval=0,log_duration=60,output_folder=ABSOLUTE_PATH %command%
  ```

- **Images:** use `grim -o OUTPUT shot.png` for single-output PNGs and [wf-recorder](https://github.com/ammen99/wf-recorder) for motion. Both were present on the host. Verify lossless RGB encoding, output size, cadence and no dropped frames before scoring clips. Record only the game output. Do not record video during performance measurements.
- **Storage:** find the actual library, not just the default Flatpak path. Associate `steamapps/appmanifest_403640.acf` and `steamapps/compatdata/403640/pfx/` with the tested install. Preserve original filename case and detect case collisions when comparing Windows resource names on Linux. Keep backups and generated files out of the game, prefix and repository.

If stock misses 60, first separate cold shader compilation from persistent stalls. Compare a **diagnostic-only** lower resolution on the same route: a large gain suggests GPU pressure; little change suggests checking frame caps, CPU work or streaming. Retest at native 1440p before approving anything.
