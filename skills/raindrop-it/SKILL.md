---
name: raindrop-it
description: Use when the user types /raindrop-it or the words "raindrop-it" followed by a link or a pasted post, to save it into Raindrop.io with a description, note, collection and tags.
---

# Raindrop It

Save the link the user gives into Raindrop.io. Do it without asking questions, except where noted below.

## Steps
1. Check for an existing bookmark with the same URL (find_bookmarks with url_pattern). If one exists, update it instead of duplicating.
2. Read the link: WebFetch the page. If the site blocks it (Facebook, Instagram, TikTok, Threads), use only what the user pasted or attached. Do not guess. If there is no text, ask the user once to paste the description or send a screenshot.
3. If the link is a GitHub repo, find the owner/repo and note the license, language and stars if shown.
4. Pick a collection from the user's existing collections. Use the closest fit. If none fits clearly, save to Unsorted and suggest 2-3 options (an existing collection, a new one with a name you choose, or custom). Do not create a collection without a yes.
5. Tags: reuse existing tags first (find_tags with exact names). Add a new tag only if none fits and the user agrees.
6. Build the bookmark: a clear title, the link without tracking parameters, a nonempty factual description of what the link contains and its key details, and a separate note with key facts, pasted post text and the source. The description belongs in Raindrop's `excerpt` field, not just in `note`.
   - If there is not enough context to write a factual description, preserve an existing nonempty description. Otherwise use "Caption not captured - add later" for an unreadable social post, or "Description unavailable - add context later" for another link. Do not guess.
7. Create with create_bookmarks or update the existing bookmark. Explicitly send the description in `excerpt` (or the field the connector schema identifies as the Raindrop description), and send the note separately. Do not rely on automatic page parsing.
8. Check the returned bookmark, or read it back if the response does not include the description. If the description is blank, correct it with an update and verify again. If the connector cannot set or verify the description, report that explicitly rather than claiming it was saved.

## Reply
One short block:
✅ Saved to <Collection>
**<Title>**
<one-line summary>
Tags: a, b, c
Add one line if something was missing (for example, the post text could not be read).

## Related links
If the user gives two related links (a site and its repo, for example), save them as two bookmarks in one project collection, link each to the other in its note, and give both the same project tag.
