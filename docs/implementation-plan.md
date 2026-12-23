# Visual remaster implementation plan

**Target:** Steam on Linux/Proton (D3D11 → DXVK → Vulkan/RADV), Radeon RX 7800 XT 16 GB, native 2560×1440. Maintain at least 60 fps in gameplay; measure 90/120 fps headroom separately. No dynamic resolution or frame generation to meet the target.

**First milestone:** one reversible *Edge of the World* pilot. Restore the painted look of a street at close range and in motion, without changing its palette, lighting, stealth readability or gameplay. Deliver a measured settings profile, 3–5 approved opaque material sets, and a yes/no result for native POM. A negative POM result does not block the texture pilot.

[Research and sources](feasibility.md) · [Automated test and acceptance plan](validation.md)

[Phase 0 evidence and reproduction steps](phase-0.md) track the installed Steam build, offline tests and outstanding runtime checks. No game changes yet.

## Git workflow

- Work directly on `develop` by default. Commit frequently at small, coherent checkpoints with descriptive messages so each change is easy to review or revert.
- Keep branches to a minimum. Use a short-lived branch only when an experiment needs isolation, not for every task or commit.
- Leave `main` to the repository owner, who will periodically promote changes from `develop` manually. Agents must not commit, merge or push to `main`.

## 0. Establish a reproducible baseline

- Follow the [Proton first-launch checklist](proton-baseline.md). Record Steam build, Proton, DXVK, runtime Mesa driver and display mode. A working Windows tool or matching executable hash does not establish Proton compatibility. Check [the applicable terms](https://store.steampowered.com/eula/403640_eula_0) and tool/model permissions before modifying or distributing anything.
- Create a local-only work directory outside the game and Git. Record executable, master/catalog and tool hashes, current mods, graphics config and save IDs. Refuse a dirty or unknown install for writes. Back up the exact pre-test state, including existing patches, config and saves; prove restore before modifying a catalog. Never edit original `.resources` or the executable in place.
- Record stock Ultra at 100% scale, adaptive resolution off, fixed FOV, AA/sharpness, exposure conditions, camera blur, HUD and frame cap. Also capture a diagnostic AA-off view if supported. Compare fresh load to settled textures to separate streaming delay from missing detail. Set up the [A/A test](validation.md#repeatable-game-runs) before accepting A/B results.

**Exit:** reproducible captures and timing for a street and harbour, a clean restore, and a compatible tool list. Until download completes, limit work to planning, tool compatibility research and synthetic test design. Mark game tests unrun.

## 1. Prove two independent paths

### A. Find the cheapest visible improvement

Test native Texture Details, View Distance and Model Details first. For an isolated filtering experiment compare stock with `DXVK_CONFIG="d3d11.samplerAnisotropy = 16" %command%`. [DXVK warns](https://github.com/doitsujin/dxvk/blob/master/dxvk.conf) that forcing all samplers can break bilinear passes; check HUD, text, shadows and fog as well as roads. Remove the override unless it clearly helps. If a working CVar path is confirmed on Proton, independently test `r_lodZoomMultiplicator` at stock, half and double the measured value. Change one variable per launch; apply creation-time settings before loading. Track the first visible LOD change for fixed landmarks. Test entity distance and shadow range separately only if they cause the observed pop.

Do not depend on [Enhanced v0.2.0](https://github.com/LeagueRaINi/dishonored-2-enhanced/releases/tag/v0.2.0) for runtime changes: its release targets native Windows D3D11, not DXVK. Only consider a separate compatibility experiment if DXVK support and the exact [executable hash](https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/README.md) are established. Compare unmodified game → tool with replacement features and overrides off → one setting on. Defaults change AO, contact shadows, filtering and other behaviour. Do not stack competing proxies or camera tools. A changed config value without a measurable visual difference is not a win.

### B. Prove a larger image reaches the screen

1. [Phase 0 confirmed a Linux build and tutorial round-trip](phase-0.md#pinned-offline-tool-check). Recheck on build/tool changes. Build the pinned [Enhanced `void-tool` CLI](https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/crates/void-tool/src/main.rs) **separately** on Linux (not the Windows injector). Use it or an equivalent reader for a read-only stock inventory. First upstream checks: `void-tool --game <root> info` and `void-tool --game <root> texmod roundtrip` (tutorial). Cross-check one DDS exported by [Void Explorer](https://www.nexusmods.com/dishonored2/mods/30) against all original levels, including streamed parts. These offline checks are not proof of delivery.
2. Select one small, uniquely identifiable opaque tile on the street. Record every material, map and catalog referring to it. Reject conflicting same-name copies. Verify its identity with a same-size checker and a distinctive colour per mip. Test Explorer and [Void Installer](https://www.nexusmods.com/dishonored2/mods/31) in a separate Wine prefix against a disposable staging copy first. Do not install .NET or mod tools into Steam's game prefix. If Wine fails, use an isolated Windows staging environment if available or validate a Linux-native patch writer on synthetic catalogs before attempting the same test. Check the generated patch and master index, then capture the target and an untouched control.
3. Repeat with twice the width and height, a diagnostic pattern **only in the new top mip**, and the original chain below it. Approach, back away, quickload, change maps, return and restart. Verify the new detail appears when close, old levels return at distance and unrelated materials are unchanged. Uninstall and compare hashes and captures with stock.
4. Initially treat GUI package/install as an operator step. Automate generation and validation on both sides. Only after a successful reference patch, implement an unattended staging adapter if needed: build a dedicated patch in a temporary directory, compare resolved entries and mip payloads with the reference, reparse, dry-run and switch the master index last with rollback. Never silently merge conflicting mods. Apply only validated patch files with the game closed. If packaging fails, stay on the settings track; do not substitute a Windows-only loader on Proton.

**Decision:** no visible new mip → stop batch upscaling. Investigate catalog selection, mip residency and size limits; continue settings work and same-resolution restoration if useful. Limit fully resident replacements to the pilot until split streaming is proven.

## 2. Generate the pilot, not the entire library

Use a small Python pipeline for inventory, recipes, images, reports and test orchestration. Evaluate [AMD Compressonator](https://github.com/GPUOpen-Tools/compressonator) on Linux for DDS/BC processing. Require signed BC5 and BC7 sRGB fixture round-trips before adoption. Use [DirectXTex](https://github.com/microsoft/DirectXTex) as an independent reference where available, not a required Windows CLI. Keep the pipeline independent of the installer.

`inventory → select → generate candidates → encode → decode and validate → stage → capture → review`

- **Inventory:** key by build, catalog, resource kind, ID, normalized path and source hash. Track material slots, referencing maps, UV/tiling policy, width/height, format and colour space, flags, alpha meaning, mip hashes and split, recipe/tool/model versions, output hash, estimated memory and review state. Cache by inputs plus recipe. Unknown semantics or differing duplicates go to review, never auto-replacement.
- **Art direction:** choose recurring plaster, brick, stone, painted wood and metal based on visible coverage. Exclude faces, text, authored signage, UI, atlases, foliage, decals, animated effects, LUTs and probes initially. Preserve brushwork, silhouettes, wear placement and intentional softness. Reject invented cracks, photographic grit, halos and contrast shifts.
- **Colour:** compare original, a conventional 2× linear-light resize and an optional conservative [SwinIR classical 2×](https://github.com/JingyunLiang/SwinIR) candidate. Use the model's expected input colour space; wrap-pad tiled surfaces, overlap and crop inference tiles. Process alpha separately. First add only a new top mip, retaining original lower levels where compatible. If the transition is visible, compare a regenerated, gamma-correct, wrap-aware chain. Keep native if neither improves gameplay views.
- **Data maps:** leave untouched initially. Later filter signed normal vectors using the verified engine convention, renormalize per mip and repack. Treat gloss, metal, occlusion, height and masks as linear data with independent channels. Do not infer physical depth from albedo brightness or sharpen painted shadows into normal maps.
- **Budget:** 2× per axis costs roughly 4× the full-chain bytes. BC7/BC5 1024² → 2048² adds 4 MiB per texture if both chains were fully resident; a resident override can cost much more relative to streamed stock. Sum per-map unique resources, measure residency and reject packs that evict neighbouring detail.

## 3. Independent experiments after the pilot

Run the POM feasibility test during the pilot, then evaluate the remaining changes one at a time. Prefer material and catalog edits consumed by the stock game. Custom renderer passes require a separate DXVK-compatible prototype and are not on the critical path. Stop after one representative scene if the required input or control is unavailable.

| Experiment | First implementation | Continue only if… |
|---|---|---|
| Native POM | During inventory search for actual `useParallaxMapping` materials and bound height maps. Prefer an existing compatible variant. Prove a reversible material parameter edit, then compare a flat field with a stepped height field on **one single-layer, opaque, tiled** surface. Verify resource availability in the same catalog, dimensions, UV scale and texels/metre. Try shallow authored mortar relief before generating heights. | Lateral motion shows the right depth direction, not just changed shading. No missing shader, seams, decal slip or costly grazing-angle shimmer. Otherwise ship normal/gloss only; a custom forward shader is separate R&D. |
| Water | Identify the failing pass with matched Water Quality settings. Test ocean reflection steps and existing foam/normal inputs independently. If edge popping dominates, evaluate a localized reflection fade rather than increasing steps. | The defect decreases across harbour, canal and dive footage; wave motion, reflected objects and waterline occlusion remain coherent. |
| Atmosphere and shadows | Isolate fog, scattering and shafts with diagnostic toggles. Try depth-aware filtering/upscale settings first, then shadow resolution and distance separately. Consider a higher-resolution shaft mask only after confirming pass dimensions, dependencies and GPU headroom. | Less banding/leakage without changing scene haze, losing distant silhouettes, or introducing trails. If only intensity changes, report no detail gain. |
| Geometry | Select one supported decorative prop with no interactions. Round-trip unchanged through Explorer/FBX first, then fix shading or bevel a single close silhouette. Preserve pivots, UVs, tangents, material slots, bounds, LOD chain and collision. | The no-op and edited prop both pass geometry and in-game checks. Otherwise use existing LODs and textures. Defer characters, world rebuilds and gameplay geometry. |

## 4. Expand by evidence

Ship the smallest approved combination first. Test one additional interior and another mission **not used for tuning** before extending a recipe to a material family. Expand in small batches by screen coverage per MiB. Require a manifest, comparison report, human approval, compatible-build list and tested uninstall for each batch. Keep game data, generated derivatives, local saves and captures private; version tools, recipes, synthetic tests and aggregate findings only. A local generator does not itself grant distribution rights.
