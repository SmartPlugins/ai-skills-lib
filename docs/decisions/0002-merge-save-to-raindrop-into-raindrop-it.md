# 0002: Merge `save-to-raindrop` into `raindrop-it`

Status: Implemented on branch `release/v0.1.0`; released in v0.1.0 once tagged
Date: 2026-12-17

## Context

`save-to-raindrop` and `raindrop-it` are meant to be the same skill with two ways of calling it. Today they are two folders with overlapping logic (63 and 30 lines). The README already calls `raindrop-it` "a lighter alias" for the same save steps. Skills have no alias mechanism: the folder name is the slash command and the `description` drives automatic triggering. Two names means two copies that drift.

## Decision

Keep one skill named `raindrop-it` (short name, gives `/raindrop-it`). Its body is built from `save-to-raindrop` (the fuller flow) plus the unique parts of `raindrop-it` listed below. Its `description` covers every way of calling it:

- a message that is mostly a URL (often shared from a phone: Facebook, Instagram, YouTube, X, articles)
- a pasted post, caption or screenshot
- `/raindrop-it` or the words "raindrop-it", with or without a URL
- short notes such as "rd", "save", "for pizza research"

Then delete `skills/save-to-raindrop/`. Optionally keep it for one release as a stub that says "use `raindrop-it`", then remove it.

## Merge checklist

The merge must not lose any behavior. Every item below exists today in one or both skills and must appear in the merged skill, or be recorded as a deliberate removal.

### Only in `save-to-raindrop` (must be carried over)

- [ ] Trigger wording: URL-only messages, optional screenshot, pasted caption, short notes ("rd", "save", "for pizza research").
- [ ] Context gathering order: attached screenshots (caption, on-screen text, account, date, comments), pasted text, WebFetch, then metadata only.
- [ ] Blocked-site handling for Facebook, Instagram, TikTok and Threads: do not guess, ask once for a paste or screenshot, then fall back to the `needs-context` tag and "Caption not captured - add later". Never ask for passwords or enter credentials.
- [ ] One quick WebSearch to identify a named product, business, tool or person.
- [ ] GitHub repo discovery in captions, comments, on-screen text and spoken names, with a WebSearch to confirm owner/repo when only a name is given.
- [ ] Title rule with example, and "not the generic platform title".
- [ ] Description rule: 2-4 sentences, concrete details (prices, recipes, addresses, tools, dates), never blank.
- [ ] Note content: raw caption, source platform, creator handle, date saved.
- [ ] Tag rules: 3-6 tags, lowercase, hyphenated; platform + content type + 2-4 topic tags; reuse existing tags first.
- [ ] Collection rule: if the user named a collection in their note, use it.
- [ ] Four-option prompt when no collection fits (Unsorted, closest existing, create new under a parent, custom). Nothing is created or moved until the user chooses; until then save to Unsorted.
- [ ] Link cleaning list: `fbclid`, `igsh`, `utm_*`, `mibextid`, `si`, keeping the parts that identify the post.
- [ ] Offline fallback: if the connector is missing, say so in one line and give the finished title, description and tags.
- [ ] Section 3b in full: repo URLs always in the main note; one question asking whether to add separate repo bookmarks (AskUserQuestion with multiSelect when available, otherwise the last line of the reply); no repo bookmark without a yes; duplicate check; title, `excerpt`, note ("Found via"), tags, collection fields; cross-link both bookmarks.
- [ ] Phone-friendly reply format, including the rule that the repo question goes last in its own paragraph.
- [ ] Batch mode: several links in one message, one reply line per bookmark, one combined repo question at the end.

### Only in `raindrop-it` (must be carried over)

- [ ] Explicit tool hints: `find_bookmarks` with `url_pattern` for the duplicate check, `find_tags` with exact names, `create_bookmarks` for saving. Keep these, since they make the steps unambiguous for the agent.
- [ ] Repo as the primary link: when the user's own link is a GitHub repo, find owner/repo and note license, language and stars. Section 3b only covers repos found *inside* another post, so this case needs its own line.
- [ ] Related links rule: two related links (a site and its repo) saved as two bookmarks in one project collection, linked to each other in their notes, with the same project tag.

### In both (keep once)

- [ ] Duplicate check by URL, update instead of creating.
- [ ] Description goes in Raindrop's `excerpt` field, separate from `note`; do not rely on automatic page parsing.
- [ ] Description fallbacks: preserve an existing nonempty description; otherwise "Caption not captured - add later" for unreadable social posts, or "Description unavailable - add context later" for other links.
- [ ] Verify after saving: read the bookmark back, fix a blank description with an update, and report plainly if the connector cannot set or verify it.
- [ ] Never create collections or new tags without a yes.

## Conflicts to resolve while merging

These are places where the two skills disagree. Decide each one and write the answer into the merged skill:

1. **Related links vs separate repo bookmarks.** `raindrop-it` puts a site and its repo in one project collection with a shared project tag. `save-to-raindrop` 3b puts repos in `Tech › Repos`. Proposed resolution: when the user supplies both links themselves, use the related-links rule; when a repo is discovered inside a post, use 3b. Confirm which collection wins.
2. **"No questions" wording.** Both say to proceed without asking, with different exceptions. The merged skill should list every allowed question in one place: missing connector, caption paste request, collection choice, new tag, repo bookmark offer.
3. **`needs-context` tag.** Only `save-to-raindrop` uses it. Keep it, since it marks bookmarks to revisit.
4. **Repo collection default.** `Tech › Repos` is specific to one Raindrop library. Keep it as a default but note it should be changed for another library (see `docs/raindrop-setup.md`).

## After merging

- [ ] Delete `skills/save-to-raindrop/` (or leave a one-release stub).
- [ ] Update the README skills table, "How the skills fit together", the install examples and the repository layout. Remove `save-to-raindrop` and describe `raindrop-it` with the combined triggers.
- [ ] Update `docs/installation.md` and any other doc that names `save-to-raindrop`.
- [ ] Update decision 0001: its hand-off step names `raindrop-it` only, which stays correct.
- [ ] Verify with a read-through diff: for each checklist item above, point at the line in the merged skill. Then dry-run three cases: a phone-shared Facebook reel with a repo in the caption, a plain article URL, and a site plus its repo sent together.

## Consequences

- One place to maintain the save logic.
- Anyone who installed `save-to-raindrop` has to switch to `raindrop-it`. Acceptable for an early, personal repo.
- The merged skill is about as long as `save-to-raindrop` today (roughly 70 lines). If it grows past that, consider moving the GitHub repo section into a `references/` file inside the skill folder.

## Merge verification (Phase 1a, 2026-12-17)

The merged `skills/raindrop-it/SKILL.md` (79 lines; description 321 characters, limit 1024) was written on branch `release/v0.1.0`. Line numbers refer to that file.

| Checklist item | Line |
|---|---|
| Trigger wording ("rd", "save", URL-only, screenshot, caption) | 3, 8 |
| Allowed-questions list (conflict 2) | 9-15 |
| No credentials | 17 |
| Context order, screenshots | 19 |
| Blocked-site handling, `needs-context` | 21-24 |
| WebSearch for a named product, business, tool or person | 25 |
| GitHub repo discovery, name-only WebSearch | 26 |
| Link itself is a repo (license, language, stars) | 27, 70 |
| Title rule and example | 30 |
| Description rule, `excerpt`, never blank | 31 |
| Note content (caption, platform, handle, date) | 32 |
| Tag rules, `find_tags`, ask before creating | 33 |
| User-named collection | 34 |
| Four-option collection prompt, Unsorted until chosen | 35-40 |
| Link cleaning list | 41 |
| Duplicate check with `find_bookmarks` / `url_pattern` | 44 |
| `create_bookmarks`, `excerpt` sent explicitly | 45 |
| Description fallbacks | 46 |
| Read back and verify | 47 |
| Connector missing fallback | 48 |
| Related links rule (conflict 1) | 52 |
| Section 3b repo flow, AskUserQuestion | 54-66 |
| `Tech › Repos` default with library note (conflict 4) | 63 |
| Phone-friendly reply | 68-76 |
| Batch mode | 78 |

Both conflicts resolved as proposed: the related-links rule applies when the user gives both links, and the repo question applies to repos found inside a post.

Still open: remove or stub `skills/save-to-raindrop/` (needs the owner's decision), and the three dry runs.
