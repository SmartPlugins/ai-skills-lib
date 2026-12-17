# 0003: License, release tagging, platform manifests and SKILL.md metadata

Status: Implemented on branch `release/v0.1.0`; released in v0.1.0 once tagged
Date: 2026-12-17

Four packaging changes that are implemented together, after decisions 0001 and 0002, so the first tagged release contains the final skill set.

## 1. License

**Decision:** add a `LICENSE` file at the repository root and reference it from the README and from each skill's frontmatter.

**License: MIT**, confirmed by the repository owner on 2026-12-17. It is short, permissive and recognized by installers and skill directories. Apache-2.0 was the alternative if an explicit patent grant mattered.

**Copyright holder:** `SmartPlugins - Arun Sashayala`, year 2026. The license line reads `Copyright (c) 2026 SmartPlugins - Arun Sashayala`.

**Why:** the README currently says "No license set yet". Without a license, others have no legal right to reuse or redistribute the skills, and some directories skip unlicensed repositories.

**Changes:**
- Add `LICENSE` with the standard MIT text and the copyright line above.
- Replace the README's "No license set yet" with the license name and a link.
- Add `license: MIT` to every `SKILL.md`.
- Set the same value in every manifest below.

## 2. Release tagging

**Decision:** tag the first release `v0.1.0` once decisions 0001, 0002 and this note are implemented, and use semantic versioning after that.

**Why:** the README documents installing a pinned version with `@<ref>`, but no tags exist, so only commit SHAs work. Pre-1.0 versions signal that the skills are still tuned to one Raindrop library.

**Rules:**
- `0.x.y`: breaking changes (renames, merged or removed skills) bump the minor version. Fixes and wording changes bump the patch version.
- The version in the manifests and in each skill's `metadata.version` matches the tag. Tags are created from `master` after the version bump is committed.
- Tag annotated (`git tag -a v0.1.0`) with a one-paragraph summary. Publishing the tag and any GitHub release is a separate step that needs the owner's go-ahead.
- Update the README's Versioning section: remove "This repository does not currently have version tags" and show an install pinned to `v0.1.0`.

## 3. Platform manifests

**Decision:** keep `skills/<name>/SKILL.md` as the single source of truth and add thin manifests that point at it. The repository is one plugin named `ai-skills-lib` that bundles all skills, with the plugin root at the repository root. No skill content is duplicated into platform folders.

Revised after the Phase 0 documentation review (see `docs/plans/phase-0-findings.md`). The first draft listed a separate manifest per platform; the current documentation makes that unnecessary.

| Platform | How it installs | What to add |
|---|---|---|
| Claude Code | Plugin marketplace | `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (one plugin, `"source": "./"`). No `skills` field: `skills/` is found by default |
| OpenAI Codex, Cursor and other Agent Plugins clients | Plugin | A root `plugin.json` in the Agent Plugins format (`$schema`, `name`, `version`, `description`, `author`, `repository`, `license`). Skills are found in `skills/` |
| OpenAI Codex marketplace | `codex plugin marketplace add` | `.agents/plugins/marketplace.json`, only if testing shows `"path": "./"` works for a plugin at the repository root; otherwise omit it |
| Codex compatibility layout | Plugin | `.codex-plugin/plugin.json`, only if the root `plugin.json` does not work when tested in Codex |
| GitHub Copilot, Gemini CLI, Antigravity, Kiro, Codex skills | Skills CLI (`npx skills add`) or manual copy | Nothing new. These read `SKILL.md` folders directly and are already covered by the README install commands |
| Claude and ChatGPT chat apps | Manual upload | Nothing new. Keep the README instructions (ZIP of the skill folder) |

**Notes and risks:**
- Manifest formats changed during 2026 and sources disagree on details. Each manifest is written from the platform's current official documentation and validated with the platform's own tool where one exists (for Claude Code, `claude plugin validate .`).
- **Cursor:** no Cursor-specific manifest is planned. Cursor's documentation could not be verified (the official URL redirected to an unrelated host). The root `plugin.json` is expected to cover it; add `.cursor-plugin/plugin.json` only if Cursor's documentation, read from a trusted source, requires it.
- **Agent Plugins specification:** only a vendor blog summary has been read, not the specification itself (agent-plugins.org). Confirm the fields before relying on anything beyond `name`.
- **Gemini CLI:** the extension manifest (`gemini-extension.json`) was not verified. Gemini installs skills from `SKILL.md` folders already, so it stays on the skills-CLI path unless the owner wants a Gemini extension too.
- Keep manifests minimal: name, description, version, license, author, repository. Every manifest repeats the version, so add a check (script or CI step) that fails when a manifest version differs from the tag or from the others.
- Manifests do not declare the Raindrop connector. Connecting it stays a documented requirement (`docs/raindrop-setup.md`).

## 4. SKILL.md metadata block

**Decision:** extend every `SKILL.md` frontmatter with `license` and a `metadata` map, using only fields the Agent Skills specification defines. Custom fields go inside `metadata`, never at the top level, so agents that validate strictly still accept the files.

```yaml
---
name: raindrop-it
description: <unchanged>
license: MIT
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.0"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---
```

**Rules:**
- `name` must match the folder name and `description` must stay within the specification limits (name up to 64 characters, description up to 1024).
- `metadata` values are strings.
- `compatibility` is optional. Use it to state the Raindrop connector requirement in one line if the platform supports it, without relying on it.
- Run the reference validator (`skills-ref validate <skill-folder>`) on each skill after editing.
- Add a short "Frontmatter" section to `docs/writing-skills.md` describing these fields, so new skills follow the same pattern.

## Implementation order

1. Implement 0001 and 0002 (skill content changes).
2. Add `LICENSE` and the frontmatter changes.
3. Add manifests, validating each against current platform documentation.
4. Add the version-consistency check.
5. Update the README (license, versioning, platform install instructions, repository layout) and `docs/installation.md`.
6. Commit, then tag `v0.1.0`.

## Sources

- Claude Code: [plugin marketplaces](https://code.claude.com/docs/en/plugin-marketplaces), [plugins reference](https://code.claude.com/docs/en/plugins-reference)
- OpenAI Codex: [build plugins](https://developers.openai.com/codex/plugins/build/)
- Agent Plugins format: [Google Developers Blog](https://developers.googleblog.com/agent-plugins-package-your-skills-tools-and-more/)
- Agent Skills specification: [agentskills.io](https://agentskills.io/specification)
- Phase 0 review: `docs/plans/phase-0-findings.md`
