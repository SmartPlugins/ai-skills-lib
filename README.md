# ai-skills-lib

A personal library of AI agent skills for saving and researching links, with Raindrop.io as the bookmark store, and for understanding and making music.

## Skills

| Skill | Trigger | What it does |
|---|---|---|
| [`raindrop-it`](skills/raindrop-it/SKILL.md) | A message that is mostly a URL, a pasted post or screenshot, `/raindrop-it`, or the words "raindrop-it", "rd" or "save" | Reads the link (asking for pasted captions when a post is blocked), writes a title, description, note and tags, picks a collection, and saves to Raindrop. Offers a separate bookmark for any GitHub repo it finds, and saves a site and its repo as a linked pair. Handles several links in one message. |
| [`bookmark-hyperalabs`](skills/bookmark-hyperalabs/SKILL.md) | A `hyperautomationlabs.co` landing page or PDF link | Finds the PDF behind a `/free/<slug>` landing page (including one hidden behind an email sign-up form, which it reveals using a placeholder address that cannot receive mail), checks it exists and matches, and uses the landing page's text as the note. Then hands the result to your bookmarking tool. |
| [`stem-and-frame`](skills/stem-and-frame/SKILL.md) | A song, recitation or music video you like, with words such as "anatomy", "recreate this" or "make one like this" | **Stem & Frame.** Reverse-engineers the sound and visuals you love into ready-to-use prompts. Measures tempo, notes, key or raga candidates, range and energy; maps the vocal style, lyric meter and video look; then writes generator prompts and new lyrics on your theme. Marks what is measured and what is an estimate. Can build a karaoke-style read-along page, without audio, timed from the song or its planned beat, write a lead sheet in Markdown (words, notes and beats under each syllable), and make karaoke tracks by removing or isolating the voice. |
| [`song-writer`](skills/song-writer/SKILL.md) | A theme, poem, rough verse or brief you want turned into a song, or a key, chord or tune problem in your own song | **Song Writer.** Writes an original song in English, Telugu, Hindi, Sanskrit and other languages: words, tune, chords. Checks that syllables, notes, bars, scale and vocal range agree, then builds a guide track, a backing track to sing over, MIDI, a lead sheet and a prompt for any music generator. Needs no music app. |
| [`verse-and-meaning`](skills/verse-and-meaning/SKILL.md) | A song, bhajan, shloka or poem whose words you want to read or understand | **Verse & Meaning.** Asks separately which script to show the words in, which language to explain them in, and how to lay it out (side by side or one column, with the meaning by verse, by line or at the end), and for recordings whether to add a timed transcription. Finds a published text, converts between Indian scripts and English letters, and explains lines, words and references. Modern copyrighted songs get an explanation and a link, not the full lyrics. |

## How the skills fit together

- `raindrop-it` is the general flow for any link.
- `bookmark-hyperalabs` resolves a Hyperautomation Labs link to a checked PDF with a description, then hands the result to a bookmarking tool: an installed skill such as `raindrop-it`, a Raindrop connector, or, if neither is available, the finished fields for you to paste. It works on its own; `raindrop-it` is recommended for the saving step but not required.
- `stem-and-frame`, `song-writer` and `verse-and-meaning` do not use Raindrop, and each works alone. Together, `stem-and-frame` covers how an existing song is built, `song-writer` makes a new one, and `verse-and-meaning` covers what the words say.

## Requirements

- A compatible agent with skills enabled.
- A compatible Raindrop.io connector, signed in, for saving bookmarks. Without it the skills give you the finished title, description and tags to paste yourself.
- For `stem-and-frame`: a browser tool to measure a link, or Python 3 with numpy plus ffmpeg to measure a file. Karaoke tracks need sherpa-onnx with two small models (120 MB); timing a page from a recording needs a speech model (about 500 MB) or a VoiceStudio app on your network. Both are optional.
- For `song-writer`: Python 3.9 or newer. The guide and backing tracks also need numpy, and ffmpeg for MP3.
- Optional, for the three music and verse skills: a computer running ComfyUI 0.50 or newer. Each skill carries its own workflows in `workflows/` (sung songs, backing music, video stills, verse card pictures). Models are separate downloads of 7 to 19 GB, listed with links by `scripts/comfy.py check`, and are never stored in this repo.
- For `verse-and-meaning`: Python 3 for the script converter; nothing else to install.

See [docs/raindrop-setup.md](docs/raindrop-setup.md) for connecting Raindrop.

## Installing the skills

### As a plugin (Claude Code, Codex and other Agent Plugins clients)

Claude Code (the marketplace is `smartplugins`; install all skills together, or just one):

```
/plugin install ai-skills-lib --marketplace SmartPlugins/ai-skills-lib
/plugin install raindrop-it --marketplace SmartPlugins/ai-skills-lib
/plugin install bookmark-hyperalabs --marketplace SmartPlugins/ai-skills-lib
/plugin install stem-and-frame --marketplace SmartPlugins/ai-skills-lib
/plugin install song-writer --marketplace SmartPlugins/ai-skills-lib
/plugin install verse-and-meaning --marketplace SmartPlugins/ai-skills-lib
```

Once the marketplace is added, the short form is `/plugin install ai-skills-lib@smartplugins` (or `raindrop-it@smartplugins`).

Codex (bundle only): add the marketplace, then install `ai-skills-lib`.

```powershell
codex plugin marketplace add SmartPlugins/ai-skills-lib
codex plugin add ai-skills-lib@smartplugins
```

For a single skill in Codex or any other agent, use the skills CLI below.

The repository root also holds an Agent Plugins `plugin.json`, which other clients that support the format can read. Plugin installs update through the platform's own plugin update flow.

### With the skills CLI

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

Replace `raindrop-it` with another skill name or use `'*'` for all skills. `bookmark-hyperalabs` works on its own, but installing `raindrop-it` with it gives it a bookmarking skill to hand off to: `--skill bookmark-hyperalabs --skill raindrop-it`. `--global` installs for your user account; omit it for the current project. `--copy` uses copies instead of symlinks.

Start a new agent session after installation and ask it to use the skill; in Copilot, you can also type `/raindrop-it`.

The CLI targets coding agents, not the ChatGPT or Claude chat apps. For Claude, [upload a ZIP of the skill folder](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills). For ChatGPT, attach the skill file to a chat and ask it to follow the instructions; this is not a CLI installation.

To update installed global skills:

```powershell
npx skills update --global
```

This updates globally installed skills, not only those from this repository. Installs and updates use the published GitHub source; local changes must be pushed first.

### Versioning

Releases are tagged with [semantic versions](https://semver.org) (`v0.1.0` is the first). While the version is below 1.0, a breaking change such as renaming, merging or removing a skill raises the minor number, and fixes raise the patch number. The version appears in `plugin.json`, `.claude-plugin/`, and each skill's `metadata.version`, and `python scripts/check_versions.py` checks that they agree.

Without a tag, the installer uses the repository's default branch. For reproducible installs, pin a tag or a full commit SHA by appending `@<ref>` to the repository name:

```powershell
npx skills add 'SmartPlugins/ai-skills-lib@v0.1.0' --skill raindrop-it --agent github-copilot --global --copy
```

Pinned installs stay on that ref; select a newer tag to move to a newer version.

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
├── LICENSE
├── plugin.json                  Agent Plugins manifest
├── .claude-plugin/              Claude Code plugin and marketplace (bundle and per-skill entries)
├── .agents/plugins/             Codex marketplace
├── .github/workflows/           Validation checks
├── scripts/check_versions.py    Checks versions agree
├── docs/
│   ├── installation.md
│   ├── raindrop-setup.md
│   ├── writing-skills.md
│   ├── decisions/               Why the repository is set up this way
│   └── plans/                   Release plans
└── skills/
    ├── raindrop-it/SKILL.md
    ├── bookmark-hyperalabs/SKILL.md
    ├── stem-and-frame/          SKILL.md, scripts/, references/, assets/
    └── verse-and-meaning/       SKILL.md, scripts/, references/
```

## Design notes

- **Ask before creating.** Collections and new tags are only created after the user says yes. Until then, bookmarks go to Unsorted.
- **Don't guess blocked content.** Facebook, Instagram, TikTok and Threads often block automated reads. The skills ask for pasted captions or screenshots, and only use the `needs-context` tag if there is no text.
- **Clean links.** Tracking parameters (`fbclid`, `utm_*`, `igsh`, `si`, `mibextid`) are stripped. Post identifiers are kept.
- **Repos are separate bookmarks, on request.** Repos found in a post are listed in the main note, and a separate bookmark is created only after a yes.

## Status

Early and personal. Skills are tuned to one Raindrop library, so collection names and tag names reflect that library.

## License

[MIT](LICENSE). Copyright (c) 2026 SmartPlugins - Arun Sashayala.
