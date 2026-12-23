# Dishonored 2 remaster — agent instructions

## Before starting

- Read the [implementation plan](docs/implementation-plan.md) and check `git status --short --branch`. Preserve unrelated work.
- Consult the [feasibility research](docs/feasibility.md) before choosing a tool or rendering technique. Distinguish community reports from results verified on this system. Update the relevant docs when findings change the plan.

## Design constraints

- Preserve Arkane’s painterly style, palette, lighting, stealth cues and gameplay. Prefer a small, reversible improvement over a global change. Prove one material or scene in-game before processing a batch.
- Target Steam on Linux/Proton with DXVK and AMD RADV, RX 7800 XT (16 GB), native 2560×1440 at **60 fps minimum**. Do not use dynamic resolution or frame generation to meet the target.

## Game files and testing

- Treat original assets and executables as read-only. Stage changes separately. Verify the installed build, back up affected files and test restoration before applying a catalog patch. Keep Windows authoring tools out of the game’s Proton prefix.
- Keep game data, generated derivatives, saves, captures and backups outside the repository. Commit tools, recipes, synthetic fixtures and aggregate results instead.
- Follow the [Proton baseline](docs/proton-baseline.md) and [validation plan](docs/validation.md). Run checks relevant to each change. For visual changes, validate generated assets, confirm the game uses them, compare matched views in motion and measure frame times and VRAM separately from capture.
- Report what ran and what remains unverified. Offline tests do not establish in-game compatibility or visual quality.

## Git workflow

- Work on `develop` by default. Commit frequently in small, coherent checkpoints with descriptive messages. Stage only your changes.
- Create a short-lived branch only when an experiment needs isolation. Do not create a branch per task or commit.
- Push only when asked. Never commit, merge or push to `main`; the owner promotes changes manually.
