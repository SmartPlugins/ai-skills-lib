# 0005: Tags follow the user's Raindrop library

Status: Accepted
Date: 2026-12-29

## Context

`raindrop-it` asked for lowercase, hyphenated tags, plus a platform tag and a content type tag (see 0002). The library it writes to uses tags like "AI Tools", "GitHub Repos" and "Recipe". On 2026-12-29, 253 Facebook, Instagram and TikTok bookmarks had no "facebook" tag and 28 bookmarks did, all saved on or after 2026-12-13. Some of those had no topic tag at all. Links that could not be read were saved with no tag, and `needs-context` did not exist in the library.

## Decision

- Read the full tag list and copy existing spellings exactly. When two tags mean the same thing, use the one with more bookmarks.
- Tag by topic only. The title carries the platform and format.
- Keep a short table of default tags in the skill, marked as belonging to one library.
- Mark any unreadable link "Needs Context", not only blocked social posts. This is the only tag the skill may create without asking.
- Every other new tag still needs a yes.

## Consequences

- This replaces the tag rule and the `needs-context` spelling recorded in 0002.
- `bookmark-hyperalabs` uses the same "Needs Context" spelling and no longer asks for lowercase tags.
- Existing bookmarks are not changed, so older "facebook", "reel" and "github" tags remain.
- Anyone else using the skill should edit the default tag table.
