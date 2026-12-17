---
name: bookmark-hyperalabs
description: Use when the user sends a hyperautomationlabs.co link (a /free/identifier landing page or a direct PDF) to find the PDF it offers, check it, and bookmark it with the landing page's description. Saves with the user's bookmarking skill or tool (such as raindrop-it or Raindrop.io), or hands back the finished fields.
license: MIT
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.0"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---

# Bookmark Hyperautomation Labs

Hyperautomation Labs posts a landing page at `https://hyperautomationlabs.co/free/{identifier}` and the real content is a PDF at `https://hyperautomationlabs.co/{identifier}.pdf`. Example: `/free/repo-offer-menu` maps to `/repo-offer-menu.pdf`.

This skill has two parts: resolve the link into a checked PDF with a description, then hand the result to whatever bookmarking tool the user has. Resolving never depends on a particular bookmark service.

## Part 1. Resolve
1. Get the identifier. From a landing page URL, take the last path segment (`repo-offer-menu`). From a PDF URL, take the filename without `.pdf`.
2. Read the landing page `https://hyperautomationlabs.co/free/{identifier}` with WebFetch. Get the title, the description of what the PDF contains, the price (free or not), and any note about the content.
3. Validate the PDF: WebFetch `https://hyperautomationlabs.co/{identifier}.pdf` and confirm it is a PDF and its title or summary matches the landing page. Stop if it fails.
   - If the PDF is not found or does not match, do NOT bookmark the PDF. Tell the user in one line which step failed, and offer to save the landing page instead with the tag `needs-context`.
4. Build the result:
   - **Link**: the PDF URL.
   - **Title**: the PDF title with "(PDF)" appended.
   - **Description**: a factual summary of the PDF, using the landing page.
   - **Note**: the landing page description and price, the landing page URL and the identifier, and the source "Hyperautomation Labs".
   - **Suggested tags**: 2-4 lowercase, hyphenated topic tags based on the content.

Do not sign up for the email list or enter any details on the landing page.

## Part 2. Hand off the result
Pass the result to the user's bookmarking tool, using the first of these that is available:

1. **A bookmarking skill that is installed**, such as `raindrop-it`. Give it the PDF link and the title, description, note and suggested tags from Part 1, and let it handle the duplicate check, collection, tags and verification.
2. **A Raindrop.io connector**, if no bookmarking skill is installed. Check for an existing bookmark with the PDF URL (update it rather than duplicating), then save the title, description (in the `excerpt` field), note and tags. Use the closest existing collection and existing tags only; do not create a collection or a new tag without the user's yes. Read the bookmark back to confirm the description was saved.
3. **Neither**: give the user the finished link, title, description, note and tags, laid out so they can paste them into any bookmarking tool, and say that nothing was saved.

## Reply
One short block:
✅ Saved to {Collection}  (or "Not saved yet: here are the fields" for option 3)
**{PDF title} (PDF)**
{one-line summary from the landing page}
Tags: a, b, c
Landing page: {link}
