---
name: raindrop-it
description: Use when the user shares a link (often from a phone, such as Facebook, Instagram, YouTube, X, TikTok or articles), a pasted post or caption, or a screenshot, and wants it researched, described and bookmarked into Raindrop.io. Also use when the user types /raindrop-it or writes "raindrop-it", "rd" or "save", with or without a URL.
license: MIT
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.3"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---

# Raindrop It

Trigger: the user's message is mostly a URL, or the user writes "raindrop-it" (with or without a URL), optionally with a screenshot, a pasted caption, or a short note like "rd", "save" or "for pizza research". Do the whole thing without asking questions, except the ones listed here:

- The Raindrop connector is missing (section 3).
- A link has no readable text: ask once for the caption, details or a screenshot (section 1).
- No existing collection fits: offer the choices in section 2. Create nothing until the user picks.
- No existing tag fits: propose one in the reply, and create it only after a yes (section 2).
- GitHub repos were found inside a post: ask once whether to bookmark them separately (section 4).

Never ask for passwords or enter credentials.

## 1. Gather context (in this order, stop when you have enough)
1. Anything the user attached: screenshots (read the caption, on-screen text, account name, date, comments visible), pasted caption text, their note.
2. WebFetch the URL. Public articles, YouTube, GitHub and blogs usually work.
3. Facebook, Instagram, TikTok and Threads often return a login wall or nothing useful. If so, do NOT guess the content. Use only the screenshot or pasted text and the URL's own metadata (page name, reel or post ID).
   - Before saving, ask the user once to paste the post's description or caption (or send a screenshot). Post descriptions often hold recipes, prices or addresses that the page itself doesn't show. Example: "I can't read this post. Paste its description (or send a screenshot) and I'll put it in the bookmark."
   - Save the bookmark with the pasted text in the description and note.
   - If the user says there is no text or can't provide it, save with the tag "Needs Context" and the description "Caption not captured - add later".
   - Treat any other link you can't read the same way, including YouTube Shorts and YouTube Music. For a music.youtube.com link, first try the same video ID at https://www.youtube.com/watch?v=<ID>, then one quick WebSearch. "Needs Context" is the one tag you may create without asking, because it lets the user list everything that still needs details. Remove it when the details are added.
4. If a product, business, tool or person is named, do one quick WebSearch to pin down what it is (official site, what it does).
5. Look for GitHub repos: any github.com/<owner>/<repo> URL in the caption, description, comments or on-screen text, or a repo named in the video (e.g. "repo name: n8n-workflows"). If only a repo name is given, do one quick WebSearch to confirm the exact owner/repo URL. Record every repo found.
6. If the link itself is a GitHub repo, find the owner/repo and note the license, language and stars if shown.

## 2. Build the bookmark
- **Title**: clear and specific, e.g. "Pizza oven dough hydration tips – @chefname (FB reel)". Not the generic platform title. For a repo: "owner/repo – <what it does in a few words>".
- **Description** (2–4 sentences): what it is, the key takeaways, and why it was likely saved, based on available evidence. Include concrete details from the caption: prices, recipes, addresses, tools, dates, links mentioned. This is Raindrop's `excerpt` field, separate from `note`; never leave it blank.
- **Note**: the raw caption text (as captured from the screenshot or paste), the source platform, the creator handle, the date saved, key facts, and any GitHub repo URLs found.
- **Tags** (usually 2–5, by topic): call `find_tags` with no arguments to get the user's full tag list, then pick from it and copy the spelling exactly, including capitals, spaces and hyphens ("AI Tools", not "ai-tools"). Raindrop treats a different spelling as a different tag, which splits the topic in two.
  - If two existing tags mean the same thing, use the one with more bookmarks ("GitHub Repos", not "github").
  - Tag what the link is about, not where it came from: no platform or format tags such as "facebook" or "reel". The title already ends with the source.
  - Start with the tags in this table, then add narrower ones that fit. Combine rows when more than one applies: a repo for a Windows app gets GitHub Repos, Tools-Desktop and Tools-Win. Skip any that are not in the user's list. (These defaults belong to one Raindrop library; change them to match yours. See docs/raindrop-setup.md.)

    | The link is | Start with | Then, if it fits |
    |---|---|---|
    | GitHub repo | GitHub Repos, plus the row for what the software is | open-source, AI Agents, Dev Tools |
    | AI skill or plugin | AI Skill or AI Plugin | Claude, Skill library |
    | AI app or service | AI Tools | Video Gen, Local AI, AI Routers, FreeAI |
    | AI explainer or course | AI Concepts or AI Learning | AI Agents, AI Architecture, MCP |
    | Software to install or use online | Tools-Desktop or Tools-Web | Tools-Win, Tools-Mac, Tools-Video, Tools-Audio |
    | Recipe | Recipe, Food | Bake, Soup, quick cook, Recipe - Air Fry |
    | Place or trip | Travel | Travel-US, Travel-IND, or the state tag |

  - If no existing tag covers the topic, save without one and propose a new tag in the reply, written the way the user's other tags are. Create it only after a yes. Don't fill the gap with a tag that doesn't fit.
- **Collection**: list the user's collections and pick the best fit by topic. If the user named a collection in their note, use that.
- **If no existing collection fits clearly**: do NOT create one silently. Suggest options and ask the user to pick, e.g.:
  1. Save to Unsorted for now
  2. Save to the closest existing collection: <name>
  3. Create a new collection: <proposed name> (under <parent, if any>)
  4. Custom: tell me where you want it, or describe your own structure
  Only create a collection or move anything after the user chooses. Until then, save to Unsorted so nothing is lost.
- **Link**: strip tracking params (`fbclid`, `igsh`, `utm_*`, `mibextid`, `si`) but keep the parts that identify the post.

## 3. Save
- Check for an existing bookmark with the same URL first (`find_bookmarks` with `url_pattern`). If found, update it instead of duplicating.
- Create with `create_bookmarks`, or update the existing bookmark. Explicitly send the nonempty description in the connector's `excerpt` field (or the field its schema identifies as the Raindrop description), and send the note separately. Do not rely on automatic page parsing or put the description only in the note.
- If the connector's schema has no excerpt or description field (the Raindrop.io connector's `create_bookmarks` and `update_bookmarks` take only title, note, tags and collection), put the description at the start of the note, then the rest of the note after a blank line. Say in the reply that the description is in the note because the connector cannot set the excerpt, so the user knows to expect it there. Check for the description in the create response, since a read-back may not return notes.
- If there is not enough context to write a factual description, preserve an existing nonempty description. Otherwise use "Caption not captured - add later" for an unreadable social post, or "Description unavailable - add context later" for another link. Do not invent details.
- Check the returned bookmark, or read it back if the response does not include the description. If the description is blank, correct it with an update and verify again. If the connector cannot set or verify the description, report that explicitly rather than claiming it was saved.
- If the connector is not connected, say so in one line and give the user the finished title, description and tags so nothing is lost.

## 4. Repos and related links

**Related links the user gave you.** If the user gives two related links (a site and its repo, for example), save them as two bookmarks in one project collection, link each to the other in its note, and give both the same project tag. This rule applies instead of the repo question below, because the user already supplied the repo.

**GitHub repos found inside a post.** If section 1 step 5 found one or more repos:
- Always put the repo URL(s) in the main bookmark's note.
- Then ask the user, once, whether to add a separate bookmark for each repo, naming it (e.g. "Want a separate bookmark for github.com/Zie619/n8n-workflows?"). Use AskUserQuestion when available (multiSelect if several repos), otherwise ask as the last line of the reply. Do not create the repo bookmark without a yes.
- On yes, check Raindrop for an existing bookmark with that repo URL first (update instead of duplicating). Create it with:
  - Link: the clean repo URL (https://github.com/owner/repo, no tracking params).
  - Title: "owner/repo – <what it does in a few words>".
  - Description (`excerpt`): a factual summary of what the repository does, or the unavailable-description fallback from section 3 when no details are available.
  - Note: what the repo is, key facts (license, stars, what's inside, how to use it), and "Found via: <main bookmark title> (<main bookmark link>)".
  - Tags: GitHub Repos, open-source (if it is) plus the 1–3 topic tags from the main bookmark, following the tag rules in section 2.
  - Collection: Tech › Repos unless a more specific collection clearly fits. (This default belongs to one Raindrop library; change it to match yours. See docs/raindrop-setup.md.)
- Apply the same description-writing and verification steps as in section 3. Then add the repo bookmark's link to the main bookmark's note, so each points to the other.

**The link itself is a repo.** Bookmark it as in the repo rules above (title, description, license, language and stars in the note, tags GitHub Repos and open-source (if it is) plus topic tags, collection Tech › Repos unless another fits). No repo question is needed.

## 5. Reply (short, phone-friendly)
One block:

✅ Saved to <Collection>
**<Title>**
<1-line summary>
Tags: a, b, c

Add one line if something was missing (e.g. the caption couldn't be read), and one if you are proposing a new tag. If a GitHub repo was found inside a post, end with the question from section 4 in its own paragraph.

## Batch mode
If several links arrive in one message, process each the same way and reply with one line per bookmark. Collect any GitHub repos found inside the posts and ask about them in a single question at the end. Two links the user gave as a related pair follow the related-links rule, not batch mode.
