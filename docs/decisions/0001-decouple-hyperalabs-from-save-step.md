# 0001: Decouple `bookmark-hyperalabs` from the save step

Status: Implemented on branch `release/v0.1.0`; released in v0.1.0 once tagged
Date: 2026-12-17

## Context

`bookmark-hyperalabs` currently depends on `raindrop-it`: it finds the PDF behind a `hyperautomationlabs.co` link and then follows the `raindrop-it` save steps. This causes two problems:

- The skill is not self-contained. Installed alone, the save flow is broken, so the README tells users to install both skills.
- The skill is tied to Raindrop, although its real job (resolving a Hyperautomation Labs link to a PDF and a description) is independent of where the bookmark ends up.

Skills are installed as self-contained folders, so a skill cannot reliably reference another skill's files.

## Options considered

- **A. Inline the save steps.** Works standalone, but duplicates the save logic across three skills and the copies drift.
- **B. Shared reference file.** One source of truth, but it must be copied into each skill folder anyway, so it needs a sync script or CI check.
- **C. Split resolve from save (chosen).** The skill resolves the link and hands the result to whatever bookmarking tool the user has.

## Decision

Option C. `bookmark-hyperalabs` does two things:

1. **Resolve** (its own job): take the `/free/<identifier>` landing page or PDF link, find the PDF, check it exists and matches, and use the landing page's text as the note. The output is a small result: PDF URL, title, description/note, suggested tags.
2. **Hand off** (not its own job): pass that result to the user's bookmarking tool, in this order:
   1. A bookmarking skill such as `raindrop-it`, if installed.
   2. A Raindrop connector, with a minimal save, if available.
   3. Otherwise, print the finished fields for the user to paste into any tool.

The fallback in step 3 needs no save logic, so nothing is duplicated and the skill works alone on any agent.

## Consequences

- `bookmark-hyperalabs` no longer requires `raindrop-it`. The README should call `raindrop-it` recommended, not required, and drop the "install both" instruction.
- Switching to another bookmark tool later only changes the hand-off step.
- The skill name stays `bookmark-hyperalabs` unless decided otherwise, because renaming breaks existing installs.
- No save logic is copied between skills, so there is nothing to keep in sync.

## Follow-ups

To be done as part of one combined plan with the other repository changes:

- Rewrite the end of `skills/bookmark-hyperalabs/SKILL.md` as a hand-off step.
- Update the README requirements and installation text.
- Consider merging `raindrop-it` and `save-to-raindrop`, since the README already describes one as a lighter alias of the other.
