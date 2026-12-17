# 0004: Marketplace brand, bundle name and per-skill plugins

Status: Implemented in v0.1.2
Date: 2026-12-17

## Context

Version 0.1.1 shipped one plugin, `ai-skills-lib`, bundling both skills, in a marketplace also named `ai-skills-lib`. Two gaps:

- The install command read `ai-skills-lib@ai-skills-lib`, which repeats itself, and the marketplace carried the name of one repository, not the publisher.
- A marketplace user could not install a single skill. Only the skills CLI (`npx skills add ... --skill <name>`) offered that.

## Decision

1. **The brand is the marketplace.** `SmartPlugins` is the publisher (the GitHub organization and the author in every manifest), and the part after the `@` in an install command is the publisher's catalog. The marketplace is named `smartplugins` in both `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json`.
2. **The bundle keeps the repository's name.** The two-skill bundle plugin is `ai-skills-lib`, so the install reads `ai-skills-lib@smartplugins`. A later library from the same publisher can join the same marketplace as its own plugin.
3. **Option B: per-skill entries for Claude Code.** `.claude-plugin/marketplace.json` has one entry per skill (`raindrop-it`, `bookmark-hyperalabs`), each with `source: ./skills/<name>`, next to the bundle entry. The entry is the manifest, because the skill folder has no `plugin.json`. Installs read `raindrop-it@smartplugins` and `bookmark-hyperalabs@smartplugins`.
4. **Codex stays bundle-only.** A Codex plugin needs a manifest and a `skills/` folder under its root, which a bare skill folder lacks. Single skills in Codex and other agents use the skills CLI.
5. **Option C (restructure so every skill is a full plugin on every platform) is deferred** until there are enough skills that a bundle is a poor default.

An earlier draft of this release named the bundle `smartplugins` inside a marketplace called `ai-skills-lib`. It was dropped before release because the brand reads better as the catalog, and a bundle named after the publisher would suggest it contains everything the publisher ships.

## Verified

- `claude plugin validate . --strict` passes, and `smartplugins` is accepted as a marketplace name.
- Claude Code installed `ai-skills-lib@smartplugins` (2 skills), `raindrop-it@smartplugins` (1 skill) and `bookmark-hyperalabs@smartplugins` (1 skill), all at 0.1.2 (project scope, local marketplace).
- Codex installed `ai-skills-lib@smartplugins` with both skills.
- Every test install was removed afterward and the Codex config was identical to before.

## Consequences

- Anyone who installed from the 0.1.1 marketplace (named `ai-skills-lib`) must add the `smartplugins` marketplace and reinstall. Version 0.1.1 did not install in Codex at all, so only Claude Code users are affected.
- Installing the bundle and a single skill together loads that skill twice; pick one.
- The bundle name and the marketplace name must each agree across the manifests, and every skill needs a marketplace entry. `scripts/check_versions.py` checks both, in addition to versions.
