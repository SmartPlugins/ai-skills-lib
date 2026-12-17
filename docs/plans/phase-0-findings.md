# Phase 0 findings

Date: 2026-12-17. Branch: `release/v0.1.0`.

Notes gathered from the official documentation before any manifest is written. Re-check the linked pages when implementing Phase 3, because these formats changed during 2026.

## Local tooling

| Tool | Status |
|---|---|
| `claude` CLI | 2.1.337, so `claude plugin validate` is available |
| `node` / `npx` | v24.6.0 / 11.12.1, so `npx skills` works |
| `python` | 3.14.7 |
| `skills-ref` | Not installed. It is a reference library from the Agent Skills project, not a package on a registry. The README says it is for demonstration, not production, and installs from a clone with `python -m venv .venv`, then `pip install -e .` inside `skills/skills-ref` of https://github.com/agentskills/agentskills. Install it in a throwaway folder outside this repo when Phase 2 needs it. |

## Claude Code

Sources: [plugins reference](https://code.claude.com/docs/en/plugins/manifest-reference), [marketplaces](https://code.claude.com/docs/en/plugin-marketplaces), [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference).

- `.claude-plugin/plugin.json`: only `name` is required (kebab-case). `version`, `description` and `author` are missing-field warnings. Also accepts `license` (SPDX id), `repository`, `homepage`, `keywords`.
- Skills in `skills/<name>/SKILL.md` at the plugin root are found by default. **No `skills` field is needed.** (A `skills` field adds to the default scan, it does not replace it.)
- `.claude-plugin/marketplace.json`: required `name`, `owner` (`name` required), `plugins[]`. Each entry needs `name` and `source`. `"source": "./"` means the repo root. The entry `name` must match the `name` in `plugin.json`.
- Keep `strict` at its default (`true`) and put no component fields in the marketplace entry, because the manifest is the authority.
- Validate: `claude plugin validate .` (add `--strict` for CI). Install: `claude plugin marketplace add SmartPlugins/ai-skills-lib`, then `claude plugin install ai-skills-lib@<marketplace-name>`.
- Avoid reserved marketplace names such as `claude-plugins-official` and anything starting with `claudeai-`.

## OpenAI Codex

Source: [build plugins](https://developers.openai.com/codex/plugins/build/), and the [submission fields](https://developers.openai.com/plugins/deploy/submission).

- The page says new packages should use the **portable Agent Plugins format: a root `plugin.json`**. `.codex-plugin/plugin.json` is described as an optional compatibility fallback. The scaffolding tool still creates the compatibility layout, so the guidance and the tooling disagree.
- Portable root `plugin.json`: `$schema` (`https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`) and `name` are required. `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords` are optional. Skills are found in `skills/` automatically, so no `skills` field.
- `.codex-plugin/plugin.json` requires many more fields (`version`, `description`, `author.name`, `interface` with listing metadata and icons, and an explicit `skills` path). The `interface` block is aimed at public directory listings.
- Marketplace file `.agents/plugins/marketplace.json`: `name`, then `plugins[]` with `name`, `source`, `policy.installation`, `policy.authentication`, `category`. The documented local source form is `{ "source": "local", "path": "./..." }`. Whether `"path": "./"` (the repo root) is accepted is **not confirmed** in the docs.
- Install: `codex plugin marketplace add SmartPlugins/ai-skills-lib`, then install from the Plugins directory in the desktop app. No `codex plugin install` command was found in the docs.

## Agent Plugins open format (cross-vendor)

Source: [Google Developers Blog, 6 Aug 2026](https://developers.googleblog.com/agent-plugins-package-your-skills-tools-and-more/). The specification itself (https://agent-plugins.org/specification) was **not read**.

- Root `plugin.json` with `name` required; skills in `skills/`, one folder each; MCP servers in `mcp.json`. It defines no install mechanism.
- Cursor, OpenAI, Microsoft, Amazon and Vercel are named as maintainers, so one root `plugin.json` probably covers Codex and Cursor. This needs confirming against the specification.

## Cursor

- **Not verified.** The fetch of `cursor.com/docs/plugins` was redirected to a different host (`docs.grok.com`), which was not followed, so no Cursor-specific fields are known.
- Working assumption: the root `plugin.json` (Agent Plugins format) covers Cursor, and a separate `.cursor-plugin/plugin.json` is skipped unless Cursor's own documentation shows it is needed. Read Cursor's documentation from a source you trust before adding one.

## Agent Skills specification

Source: [agentskills.io/specification](https://agentskills.io/specification).

| Field | Rule |
|---|---|
| `name` | Required. 1-64 characters, lowercase letters, digits and single hyphens, no leading or trailing hyphen, must match the folder name |
| `description` | Required. 1-1024 characters |
| `license` | Optional. A license name or a reference to a bundled license file |
| `compatibility` | Optional. Up to 500 characters |
| `metadata` | Optional. A map of **string** keys to **string** values (quote versions: `version: "0.1.0"`) |
| `allowed-tools` | Optional, experimental. Space-separated string |

No other frontmatter fields are defined.

## Decisions to take into Phase 3

These adjust decision 0003, which listed one manifest per platform:

1. **Claude Code:** `plugin.json` and `marketplace.json` as planned. No `skills` field.
2. **Codex and Cursor:** start with the root `plugin.json` in the Agent Plugins format, which Codex's own documentation recommends for new packages. Add `.codex-plugin/plugin.json` only if the root manifest does not work when tested in Codex.
3. **Codex marketplace:** `.agents/plugins/marketplace.json` is useful only if `"path": "./"` works. Test with `codex plugin marketplace add .` before committing to it. If it fails, drop the file; the Codex CLI can still install from the repository's skills via the skills CLI.
4. **Cursor-specific manifest:** dropped from the plan unless Cursor's documentation, read from a trusted source, requires it.
5. **Version check:** the script covers `.claude-plugin/plugin.json`, the marketplace entry, root `plugin.json`, and each `SKILL.md` `metadata.version`.

## Open items

- Confirm the Agent Plugins specification text (fields beyond `name`, handling of `license` and `repository`).
- Test `"path": "./"` for the Codex marketplace.
- Find a trustworthy Cursor documentation source.

## Resolved in Phase 3

- Agent Plugins specification v1.1.0 read: `$schema` and `name` are required, `$schema` must be exactly `https://agent-plugins.org/schemas/1.1.0/plugin.schema.json`, unknown top-level fields are reported and ignored, skills are found in `skills/`. Codex's page showed the 1.0.0 schema URL, so re-check which schema versions Codex accepts if a client rejects the manifest.
- Codex marketplace with `"path": "./"` works (tested with Codex CLI 0.172.0).
- Cursor-specific manifest remains unverified and is not included.
