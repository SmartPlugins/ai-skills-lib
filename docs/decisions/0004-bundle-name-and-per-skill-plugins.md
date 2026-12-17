# 0004: Bundle plugin name and per-skill plugin entries

Status: Implemented in v0.1.2
Date: 2026-12-17

## Context

Version 0.1.1 shipped one plugin, `ai-skills-lib`, bundling both skills, in a marketplace also named `ai-skills-lib`. Two gaps:

- The install command read `ai-skills-lib@ai-skills-lib`, which repeats itself.
- A marketplace user could not install a single skill. Only the skills CLI (`npx skills add ... --skill <name>`) offered that.

## Decision

1. **Rename the bundle plugin to `smartplugins`.** The marketplace keeps the name `ai-skills-lib`, so the install is `smartplugins@ai-skills-lib` (or `/plugin install smartplugins --marketplace SmartPlugins/ai-skills-lib`). The name is changed in `.claude-plugin/plugin.json`, the root `plugin.json`, both marketplace files and the CI install step.
2. **Option B: per-skill entries for Claude Code.** `.claude-plugin/marketplace.json` gains one entry per skill (`raindrop-it`, `bookmark-hyperalabs`), each with `source: ./skills/<name>`, next to the bundle entry. The entry is the manifest, because the skill folder has no `plugin.json`.
3. **Codex stays bundle-only.** A Codex plugin needs a manifest and a `skills/` folder under its root, which a bare skill folder lacks. Single skills in Codex and other agents use the skills CLI.
4. **Option C (restructure so every skill is a full plugin on every platform) is deferred** until there are enough skills that a bundle is a poor default.

## Verified

- `claude plugin validate . --strict` passes with the per-skill entries.
- Claude Code installed `raindrop-it@ai-skills-lib` and `bookmark-hyperalabs@ai-skills-lib` each as a single-skill plugin, and `smartplugins@ai-skills-lib` as the two-skill bundle (project scope, local marketplace).
- Codex installed `smartplugins@ai-skills-lib` with both skills.
- Every test install was removed afterward and the Codex config was identical to before.

## Consequences

- Anyone who installed `ai-skills-lib` from the 0.1.1 marketplace must install `smartplugins` instead. Version 0.1.1 did not install in Codex at all, so only Claude Code users are affected.
- Installing the bundle and a single skill together loads the skill twice; pick one.
- Plugin names must now agree across four files, and every skill needs a marketplace entry. `scripts/check_versions.py` checks both, in addition to versions.
