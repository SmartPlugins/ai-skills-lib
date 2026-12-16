# ai-skills-lib

A personal library of Claude skills for saving, organizing and researching links, with Raindrop.io as the bookmark store.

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

- Claude with skills enabled (Claude app, Claude Code or a compatible agent).
- The Raindrop.io connector, signed in. Without it the skills still produce the finished title, description and tags so you can paste them yourself.

See [docs/raindrop-setup.md](docs/raindrop-setup.md) for connecting Raindrop.

## Installing the skills

To install all skills for GitHub Copilot in VS Code, run in PowerShell:

```powershell
npx skills add SmartPlugins/ai-skills-lib --skill '*' --agent github-copilot --global --copy
```

This uses the third-party [skills CLI](https://github.com/vercel-labs/skills) and requires Node.js 22.20 or newer. Start a new Copilot chat after installation, then type `/raindrop-it` or ask Copilot to use the skill.

To install a specific skill, replace `'*'` with its name. If installing `bookmark-hyperalabs`, also install `raindrop-it`, which it depends on. For Claude Code, replace `github-copilot` with `claude-code`.

To update installed global skills:

```powershell
npx skills update --global
```

Saving bookmarks also requires a compatible Raindrop.io connector; installing the skills does not connect it.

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
