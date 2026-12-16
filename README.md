# ai-skills-lib

A personal library of AI agent skills for saving, organizing and researching links, with Raindrop.io as the bookmark store.

## Skills

| Skill | Trigger | What it does |
|---|---|---|
| [`save-to-raindrop`](skills/save-to-raindrop/SKILL.md) | A message that is mostly a URL, or "raindrop-it" | Reads the link (asking for pasted captions when a post is blocked), writes a title, description, note and tags, picks a collection, and saves to Raindrop. Offers a separate bookmark for any GitHub repo it finds. |
| [`raindrop-it`](skills/raindrop-it/SKILL.md) | `/raindrop-it` or the words "raindrop-it" | A shorter save flow for one or two links. Handles related pairs (a site and its repo) in one project collection. |
| [`bookmark-hyperalabs`](skills/bookmark-hyperalabs/SKILL.md) | A `hyperautomationlabs.co` landing page or PDF link | Bookmarks the PDF behind a `/free/<identifier>` landing page, using the landing page's text as the note. Checks the PDF exists and matches before saving. |

## How the skills fit together

- `save-to-raindrop` is the general flow for any link.
- `raindrop-it` is a lighter alias for the same save steps.
- `bookmark-hyperalabs` finds the PDF, validates it, and then follows the `raindrop-it` save steps.

## Requirements

- A compatible agent with skills enabled.
- A compatible Raindrop.io connector, signed in. Without it the skills can produce the finished title, description and tags for you to paste yourself.

See [docs/raindrop-setup.md](docs/raindrop-setup.md) for connecting Raindrop.

## Installing the skills

The third-party [skills CLI](https://github.com/vercel-labs/skills) requires Node.js 22.20 or newer. To install all skills for GitHub Copilot in VS Code, run in PowerShell:

```powershell
npx skills add SmartPlugins/ai-skills-lib --skill '*' --agent github-copilot --global --copy
```

Replace `github-copilot` with the target agent:

| Agent | `--agent` value |
|---|---|
| GitHub Copilot | `github-copilot` |
| OpenAI Codex | `codex` |
| Claude Code | `claude-code` |
| Antigravity | `antigravity` |
| Kiro CLI | `kiro-cli` |

For example, to install one skill for several agents at once:

```powershell
npx skills add SmartPlugins/ai-skills-lib --skill raindrop-it --agent codex --agent claude-code --agent antigravity --agent kiro-cli --global --copy
```

Replace `raindrop-it` with another skill name or use `'*'` for all skills. If installing `bookmark-hyperalabs`, also install `raindrop-it`, which it depends on; select both with `--skill bookmark-hyperalabs --skill raindrop-it`. `--global` installs for your user account; omit it for the current project. `--copy` uses copies instead of symlinks.

Start a new agent session after installation and ask it to use the skill; in Copilot, you can also type `/raindrop-it`.

The CLI targets coding agents, not the ChatGPT or Claude chat apps. For Claude, [upload a ZIP of the skill folder](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills). For ChatGPT, attach the skill file to a chat and ask it to follow the instructions; this is not a CLI installation.

To update installed global skills:

```powershell
npx skills update --global
```

This updates globally installed skills, not only those from this repository. Installs and updates use the published GitHub source; local changes must be pushed first.

### Versioning

Version tags are optional: without one, the installer uses the repository's default branch. For reproducible installs, the CLI supports pinning a full commit SHA or an existing Git tag by appending `@<ref>` to the repository name. Replace `<full-commit-sha>` below with a published commit SHA:

```powershell
npx skills add 'SmartPlugins/ai-skills-lib@<full-commit-sha>' --skill raindrop-it --agent github-copilot --global --copy
```

Pinned installs stay on that ref; select a newer commit or tag to move to a newer version. This repository does not currently have version tags.

Saving bookmarks also requires a compatible Raindrop.io connector; installing the skills does not connect it. Connector availability and supported tools vary by agent.

Copy a skill folder into your skills directory, or add it through your Claude app's skill settings:

```
skills/<skill-name>/SKILL.md
```

Manually installed copies do not update automatically; copy or save them again after changing the source.

See [docs/installation.md](docs/installation.md).

## Repository layout

```
ai-skills-lib/
├── README.md
├── docs/
│   ├── installation.md
│   ├── raindrop-setup.md
│   └── writing-skills.md
└── skills/
    ├── save-to-raindrop/SKILL.md
    ├── raindrop-it/SKILL.md
    └── bookmark-hyperalabs/SKILL.md
```

## Design notes

- **Ask before creating.** Collections and new tags are only created after the user says yes. Until then, bookmarks go to Unsorted.
- **Don't guess blocked content.** Facebook, Instagram, TikTok and Threads often block automated reads. The skills ask for pasted captions or screenshots, and only use the `needs-context` tag if there is no text.
- **Clean links.** Tracking parameters (`fbclid`, `utm_*`, `igsh`, `si`, `mibextid`) are stripped. Post identifiers are kept.
- **Repos are separate bookmarks, on request.** Repos found in a post are listed in the main note, and a separate bookmark is created only after a yes.

## Status

Early and personal. Skills are tuned to one Raindrop library, so collection names and tag names reflect that library.

## License

No license set yet.
