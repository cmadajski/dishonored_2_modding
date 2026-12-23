# Dishonored 2: what can we actually improve?

**Recommendation:** start with a small Karnaca street, not a full-game texture pack. Compare stock Ultra at native resolution with better filtering and static level of detail (LOD). Then test whether the game displays a larger texture and whether one stone surface can use native parallax occlusion mapping (POM). Those experiments determine whether to invest in asset generation or renderer work.

This is preliminary research on the **2016 PC game**, not a tested mod. No game build, assets, or GPU captures were supplied in this repo. Evidence below distinguishes developer statements, community observations, and proposals. See the [implementation and test plan](implementation-plan.md) for pass/fail criteria.

| Priority | Feature | Feasibility on retail PC | What would justify further work? |
|---|---|---|---|
| 1 | Native resolution, filtering, static LOD | High for testing; gain varies | Sharper receding street and later silhouette changes at fixed FOV, without shimmer or traversal stalls. |
| 2 | Selective 2× texture restoration | Established swaps; verify resizing and streaming | One conspicuous replacement, then a visible new top mip after reload. |
| 3 | Material depth on masonry | Plausible native path, **not** a global switch | One opaque material with a known height field and view-dependent displacement. |
| 4 | Water | Moderate for tuning; low for replacing the pass | Reduce a reproducible reflection artifact on the harbour without breaking canals or underwater views. |
| 4 | Fog, light shafts, shadows | Moderate for filtering; low for higher internal volume resolution | Less leakage at a backlit edge with the original light distribution. |
| 5 | Improved meshes | Demonstrated for some models; low for world-wide changes | One noninteractive prop survives round-trip, LOD swaps, lighting and culling. |

## Linux target: prefer data over renderer hooks

The table rates engine capabilities; **Proton compatibility is a separate test**. The target is the Steam build through [Proton](https://github.com/ValveSoftware/Proton#runtime-config-options) and [DXVK](https://github.com/doitsujin/dxvk), translating D3D11 to Vulkan on the RX 7800 XT. [Valve's compatibility report](https://store.steampowered.com/saleaction/ajaxgetdeckappcompatibilityreport?nAppID=403640) reports functional SteamOS startup, not mod compatibility or 1440p performance. See the [host-specific baseline](proton-baseline.md).

Prioritize native settings, reversible catalog patches and existing shader variants. These leave translation to Proton. Treat external camera tools, live console-variable (CVar) editors and replacement render passes as unverified on this stack. Enhanced v0.2.0 explicitly targets native D3D11 without DXVK; investigate its offline readers independently of its runtime DLL. If no safe CVar path works, restrict LOD to menu settings and defer custom water and fog passes.

## What the engine gives us

[Former Arkane lighting programmer Benoît Mayaux](https://patapom.com/blog/about/) describes [moving away from id Tech 5's megatexture](https://patapom.com/blog/Lighting/Dishonored2/main/) and a [forward renderer with probe-based lighting](https://patapom.com/blog/Lighting/Dishonored2/DishoProbeBased/). Do not assume a generic id Tech texture injector or a full screen-space buffer of material normals and roughness. [Community frame analysis][reflections] reports no such general-purpose buffer. A conventional final-image filter can change contrast but cannot displace the UVs used to sample a material. A native shader change is a different class of mod.

[Arkane's architecture talk, slides 8 and 17][architecture] describes Umbra visibility, batched draws and separate shadow-caster culling. [Simon Rodriguez's PC frame analysis][frame] corroborates D3D11 tiled forward rendering. The talk is pre-release; the captures illustrate particular scenes, not every build or quality preset.

[Bethesda's PC updates 1.2 and 1.3][patches] document resolution scaling, temporal AA sharpness, motion blur, changes to Texture Details and a Water Quality fix for canals and pools. Update 1.2 removed an ineffective Fog Quality setting; [Game Update 2][patch2] subsequently mentions both Fog Quality persistence and volumetric lighting fixes. Don't assume a working quality slider from either note. Check the installed build. First separate low source resolution from dynamic resolution, temporal blur, filtering and missing streamed mips.

### Asset delivery: two different workflows

**Start with the established patch workflow.** [Void Explorer][explorer] documents DDS export/import with mips, upscaling, text editing and FBX support; [Void Installer][installer] manages backups and dedicated `gameN_voidmod` patches. Published [texture swaps][swap] and a [custom model demonstration][fbx] are much stronger evidence than an extractor. The tools' author reports Steam testing. Neither Wine compatibility nor an unattended interface was verified. Separate the Windows authoring tools from the resulting data patch; test the patch in the stock Proton game. The installer changes `master.index`; conflicts are last-installed-wins. [Void Gate's independent writer][writer] documents this layout, but has machine-specific paths. Treat it as a reference, not an installer to run blindly.

**Use open tooling for inspection and automation. See [local Phase 0 results](phase-0.md#pinned-offline-tool-check) for the standalone Linux CLI build and tutorial checks; the upstream reports below are not Proton runtime results.**

- [disrev][disrev] and [Dishonored 2 Enhanced's archive notes][archives] describe `base/master.index`, group/patch indexes, `.resources` and shared data. The [image format][bim] supports **split resolution levels (mips)**: a `.bimage7` base can contain only small mips; `.bimage7_mip0` is then the full-size level. Upscaling only the base would manufacture detail from a thumbnail.
- [Enhanced v0.2.0][release] is a promising Windows/Steam D3D11 toolchain, **not an SDK**. Its [texture report, §§5–6][tex] documents byte-identical offline rewrites of 1,491 tutorial base images and 2,231 mip parts. Its [status, G3][status] explicitly says the game-side override was not run in-game. Neither a successful export nor a parser round-trip establishes that a mod will load.
- Enhanced's alternative is a name-based runtime override. The [load-path investigation][tex] reports archive priority over loose files and GPU textures created empty then populated/reallocated as mips stream. Neither dropping DDS files into `base/` nor hashing just the initial D3D11 texture data is a sound primary plan. The candidate loader's DDS path keeps **every mip resident**. Its raw override path accepts split resources, but that is another runtime experiment.
- [Material declarations][materials] can reference multiple UV sets, masks and layers. [Tutorial data][bim] includes BC7 sRGB colour, BC5 signed normals and BC4 masks. Preserve the exact format, transfer function, alpha and usage of each image. [Material analysis][ark] describes gloss rather than direct roughness, and nonstandard normal reconstruction. A generic model applied to every channel would change the lighting.

### POM: try what's already there

A [public snapshot of `arkDefault`][main-shader] calls a [conditional parallax helper][pom] which uses a [height-field ray march][march] on layer 0. The [option declaration][pom-option] defaults off. Relevant names include `useParallaxMapping`, `heightMap`, `parallaxHeight_cm`, `texelsPerMeter`, `parallaxMaxStepsCount` and `parallaxHeightMapSize`. The latter is explicit, so resizing the height map without updating its metadata is unsafe. This is separate from reflection-probe parallax correction.

That is evidence of an authored feature, **not** proof that a compatible compiled shader variant exists on the target PC build, that editing a declaration selects it, or that arbitrary new texture names load. [Build 17576867 inventory](phase-0.md#build-17576867-results) found one enabled `arkDefault` material with a direct height binding in the Dunwall tower dependency list; the enabled pilot references were decals. Do not extrapolate those decals to street masonry. The [candidate override validator][validator] checks raw non-image resources for existence, not material correctness. If activation fails, keep normal/gloss improvements and defer custom shader work. POM cannot repair silhouettes, collision or shadow geometry.

### Which controls are credible?

- **Filtering:** one [Ultra dump][options] reports `image_anisotropy = 1`, but the [ordinary][aniso] and [HQ][aniso-hq] sampler declarations specify 4 and 16. Don't infer 1× everywhere or promise a gain from setting 16. Check actual sampling and matched oblique views.
- **LOD:** [Void Camera's retail tests][lod] report better static detail with a lower `r_lodZoomMultiplicator`; Enhanced's direction hypothesis differs. Test both sides of the observed baseline. Entity `lod_dist_*`, shadow range, texture mips and far clip are separate. [Environment artist Mathieu Gasperin, “Vistas”][vistas] describes deliberately simplified distant scenery with its own lighting. Forcing LOD won't restore geometry that isn't there, and removing haze can expose the illusion.
- **Water:** [ocean observations E050][status] describe separate velocity and colour work and an Ultra run already at `r_water_ScreenSpaceMaxStepsCount = 128`. [Captured water passes][water-frame] and [shading declarations][water] show screen-space reflections and refraction, with foam and caustics already present. More ray steps won't recover off-screen information. Prefer fixing edge fades or temporal instability to replacing the wave simulation. Test ocean and local water separately.
- **Atmosphere:** [retail CVar names][cvars] include `r_fogBlurRadius`, `r_fogNearestUpscale`, `r_atmGodRaysDepthSharpness` and separate fog, scattering and god-ray toggles. [Captured fog and volumetric lighting][fog-frame] ran at half resolution; the [sun-shaft mask][rays] ran at 1/16 per axis. These are distinct targets. [Fog temporal filtering][fog] uses reduced-resolution depth. Filtering and intensity are not volumetric sample count. No verified general volume-resolution control was found. Raising internal resolution would require matching depth, allocation, history and composite changes. Test shadow cascades separately; extending range alone can reduce nearby density.
- **Geometry:** the [FBX demo][fbx] lost visible weapon upgrades; a separate [re-rigged arm mod][rig] shows some skinned edits are possible. Neither proves general [static entity `.bmodel`][props] re-import. [World `.bwm`][world], visibility, physics and probe associations are distinct. Start with shading fixes and existing LODs; do not automate world subdivision.

[architecture]: https://www.slideshare.net/slideshow/umbra-ignite-2015-jrmy-virga-dishonored-2-rendering-engine-architecture-overview-moving-to-multitasking/52801359
[frame]: https://blog.simonrodriguez.fr/articles/2026/05/a_frame_analysis_of_dishonored_2.html#toc_0
[water-frame]: https://blog.simonrodriguez.fr/articles/2026/05/a_frame_analysis_of_dishonored_2.html#toc_16
[fog-frame]: https://blog.simonrodriguez.fr/articles/2026/05/a_frame_analysis_of_dishonored_2.html#toc_15
[rays]: https://blog.simonrodriguez.fr/articles/2026/05/a_frame_analysis_of_dishonored_2.html#toc_24
[patch2]: https://bethesda.net/en-US/news/dishonored-2-update-custom-difficulty-and-mission-select
[vistas]: https://80.lv/articles/modular-design-in-dishonored-2
[explorer]: https://www.nexusmods.com/dishonored2/mods/30
[installer]: https://www.nexusmods.com/dishonored2/mods/31
[swap]: https://www.nexusmods.com/dishonored2/mods/175
[fbx]: https://www.nexusmods.com/dishonored2/mods/79
[rig]: https://www.nexusmods.com/dishonored2/mods/165
[writer]: https://github.com/XeRn10/dishonored2-void-gate/blob/8e252318f28fa5fd392b832c70e47d0ff699a581/tools/d2install.py#L1-L80

[patches]: https://store.steampowered.com/news/posts/?appids=403640&enddate=1480533572&feed=steam_community_announcements
[disrev]: https://github.com/chipolux/disrev/blob/e9cf30eec5fa3d35eeef9c448f12f8c711a5914c/readme.md
[release]: https://github.com/LeagueRaINi/dishonored-2-enhanced/releases/tag/v0.2.0
[archives]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/formats/archives.md
[bim]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/formats/bim.md
[tex]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/texture-replacement.md
[validator]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/crates/void-formats/src/texmod.rs#L300-L360
[status]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/STATUS.md
[reflections]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/reflections.md
[options]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/lighting-options.md
[materials]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/formats/material.md
[ark]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/formats/arkdefault.md
[props]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/formats/bmodel.md
[world]: https://github.com/LeagueRaINi/dishonored-2-enhanced/blob/v0.2.0/docs/formats/bwm.md
[lod]: https://github.com/AnticOwl/VoidCamera-Dishonored2/blob/adc43c1bdc31d9ec9787325463864dd93554de16/research/Dishonored2_LOD_Cvars_Retail_v1.md#L131-L181
[cvars]: https://github.com/LordRadai/Dishonored2-Debug/blob/ed1a72be2cec4ae5542524b72da8680b7280c09e/cvars.md
[main-shader]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderprog/arkdefault.decl#L168-L174
[pom]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderprog/arkdefaulthelpers.decl#L51-L77
[march]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderprog/parallaxselfshadow.decl#L8-L26
[pom-option]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderparm/useparallaxmapping.decl
[aniso]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderparm/anisotropicsampler.decl
[aniso-hq]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderparm/anisotropicsamplerhq.decl
[water]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderprog/arkwaterhelpers.decl#L68-L112
[fog]: https://github.com/AndrewBetson/Void-Dishonored2Shaders/blob/19ba6ff4249ab8c8bc86b1c2acb79e165280aab7/renderprog/atm/distancefog/temporal.decl#L39-L55
