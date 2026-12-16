---
name: save-to-raindrop
description: Use when the user shares a link (often from their phone, e.g. Facebook, Instagram, YouTube, X, articles) and wants it researched, described and bookmarked into Raindrop.io.
---

# Save to Raindrop

Trigger: the user's message is mostly a URL, or the user writes "raindrop-it" (with or without a URL) (optionally with a screenshot, pasted caption, or a short note like "rd", "save", "for pizza research"). Do the whole thing without asking questions unless the Raindrop connector is missing, or to offer a separate bookmark for a GitHub repo (see 3b).

## 1. Gather context (in this order, stop when you have enough)
1. Anything the user attached: screenshots (read the caption, on-screen text, account name, date, comments visible), pasted caption text, their note.
2. WebFetch the URL. Public articles, YouTube, GitHub, blogs usually work.
3. Facebook / Instagram / TikTok / Threads often return a login wall or nothing useful. If so, do NOT guess the content. Use only the screenshot/pasted text and the URL's own metadata (page name, reel/post ID). If there is truly nothing, still save it, set the description to "Caption not captured - add later" and add the tag `needs-context`.
   - Before saving, ask the user once to paste the post's description/caption text (or send a screenshot). Post descriptions often hold recipes, prices or addresses that the page itself doesn't show. Example: "I can't read this post. Paste its description (or send a screenshot) and I'll put it in the bookmark." Save the bookmark with the pasted text in the description and note. Only if the user says there is no text, save with the tag `needs-context` and the description "Caption not captured - add later". Do not ask for passwords or enter credentials.
4. If a product, business, tool or person is named, one quick WebSearch to pin down what it is (official site, what it does).
5. Look for GitHub repos: any github.com/<owner>/<repo> URL in the caption, description, comments, on-screen text, or named in the video (e.g. "repo name: n8n-workflows"). If only a repo name is given, one quick WebSearch to confirm the exact owner/repo URL. Record every repo found.

## 2. Build the bookmark
- **Title**: clear and specific, e.g. "Pizza oven dough hydration tips – @chefname (FB reel)". Not the generic platform title.
- **Description** (2–4 sentences): what it is, the key takeaways, and why it was likely saved, based on available evidence. Include concrete details from the caption: prices, recipes, addresses, tools, dates, links mentioned. This is Raindrop's `excerpt` field, separate from `note`; never leave it blank.
- **Note**: the raw caption text (as captured from the screenshot/paste), the source platform, the creator handle, and the date saved.
- **Tags** (3–6, lowercase, hyphenated): platform (facebook, youtube…), content type (reel, article, tool, recipe), and 2–4 topic tags. Before inventing tags, check existing tags in Raindrop and reuse matching ones.
- **Collection**: list the user's collections and pick the best fit by topic. If the user named a collection in their note, use that.
- **If no existing collection fits clearly**: do NOT create one silently. Suggest options and ask the user to pick, e.g.:
  1. Save to Unsorted for now
  2. Save to the closest existing collection: <name>
  3. Create a new collection: <proposed name> (under <parent, if any>)
  4. Custom: tell me where you want it, or describe your own structure
  Only create a collection or move anything after the user chooses. Until then, save to Unsorted so nothing is lost.
- **Same rule for tags**: reuse existing built-in tags first. Create a new tag only if no existing tag fits and the user agrees.
- **Link**: strip tracking params (fbclid, igsh, utm_*, mibextid, si) but keep the parts that identify the post.

## 3. Save
- Check for an existing bookmark with the same URL first; if found, update it instead of duplicating.
- On create and update, explicitly send the nonempty description in the connector's `excerpt` field (or the field its schema identifies as the Raindrop description), and send the note separately. Do not rely on automatic page parsing or put the description only in the note.
- If there is not enough context to write a factual description, preserve an existing nonempty description. Otherwise use "Caption not captured - add later" for an unreadable social post, or "Description unavailable - add context later" for another link; do not invent details.
- Check the returned bookmark, or read it back if the response does not include the description. If the description is blank, correct it with an update and verify again. If the connector cannot set or verify the description, report that explicitly rather than claiming it was saved.
- If the connector is not connected, say so in one line and give the user the finished title/description/tags so nothing is lost.

## 3b. GitHub repos found
If step 5 of section 1 (GitHub repo lookup) found one or more GitHub repos:
- Always put the repo URL(s) in the main bookmark's note.
- Then ask the user, once, whether to add a separate bookmark for each repo, naming it (e.g. "Want a separate bookmark for github.com/Zie619/n8n-workflows?"). Use AskUserQuestion when available (multiSelect if several repos), otherwise ask as the last line of the reply. Do not create the repo bookmark without a yes.
- On yes: check Raindrop for an existing bookmark with that repo URL first (update instead of duplicating). Create it with:
  - Link: the clean repo URL (https://github.com/owner/repo, no tracking params).
  - Title: "owner/repo – <what it does in a few words>".
  - Description (`excerpt`): a factual summary of what the repository does, or the unavailable-description fallback above when no details are available.
  - Note: what the repo is, key facts (license, stars, what's inside, how to use it), and "Found via: <main bookmark title> (<main bookmark link>)".
  - Tags: github, open-source (if it is) plus the 1–3 topic tags from the main bookmark; reuse existing tags.
  - Collection: Tech › Repos unless a more specific collection clearly fits.
- Apply the same description-writing and verification steps as in section 3. Then add the repo bookmark's link to the main bookmark's note, so each points to the other.

## 4. Reply (short, phone-friendly)
One block:
✅ Saved to <Collection>
**<Title>**
<1-line summary>
Tags: a, b, c
Plus one line if something was missing (e.g. caption couldn't be read).
If a GitHub repo was found, end with the question from 3b in its own paragraph.

## Batch mode
If several links arrive in one message, process each the same way and reply with one line per bookmark. Collect any GitHub repos from all of them and ask about them in a single question at the end.
