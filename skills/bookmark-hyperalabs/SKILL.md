---
name: bookmark-hyperalabs
description: Use when the user sends a hyperautomationlabs.co link (a /free/identifier landing page or a direct PDF) to bookmark the PDF it offers into Raindrop.io with the landing page's description.
---

# Bookmark Hyperautomation Labs

Hyperautomation Labs posts a landing page at `https://hyperautomationlabs.co/free/{identifier}` and the real content is a PDF at `https://hyperautomationlabs.co/{identifier}.pdf`. Bookmark the PDF, and use the landing page for the description and note. Example: `/free/repo-offer-menu` maps to `/repo-offer-menu.pdf`.

## Steps
1. Get the identifier. From a landing page URL, take the last path segment (`repo-offer-menu`). From a PDF URL, take the filename without `.pdf`.
2. Read the landing page `https://hyperautomationlabs.co/free/{identifier}` with WebFetch. Get the title, the description of what the PDF contains, the price (free or not), and any note about the content.
3. Validate the PDF: WebFetch `https://hyperautomationlabs.co/{identifier}.pdf` and confirm it is a PDF and its title or summary matches the landing page. Stop if it fails.
   - If the PDF is not found or does not match, do NOT bookmark the PDF. Tell the user in one line which step failed, and offer to save the landing page instead with the tag `needs-context`.
4. Check for an existing bookmark for the PDF URL (find_bookmarks with url_pattern). If one exists, update it instead of duplicating.
5. Build the bookmark, then save it by following the `raindrop-it` skill (steps 4 to 8 there): the link is the PDF URL, the title is the PDF title with "(PDF)" appended, and the description (`excerpt`) summarizes the PDF using the landing page. The separate note holds the landing page description and price, the landing page URL and the identifier, and the source "Hyperautomation Labs".
6. Collection: use the closest existing collection, which is usually Tech › Repos for repo lists. Do not create a collection without the user's yes.
7. Tags: reuse existing tags only. Add a new tag only if the user agrees.

## Reply
One short block:
✅ Saved to {Collection}
**{PDF title} (PDF)**
{one-line summary from the landing page}
Tags: a, b, c
Landing page: {link}

Do not sign up for the email list or enter any details on the landing page.
