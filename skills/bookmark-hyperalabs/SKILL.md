---
name: bookmark-hyperalabs
description: Use when the user sends any hyperautomationlabs.co link (a /free landing page or a direct PDF), even if they only paste the URL, to find the PDF it offers, including one hidden behind an email sign-up form, check it, and bookmark it with the landing page's description. Make sure to use this skill whenever a hyperautomationlabs.co link appears with a request to save, bookmark or raindrop it. It saves with the user's bookmarking skill or tool (such as raindrop-it or Raindrop.io), or hands back the finished fields.
license: MIT
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.3"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---

# Bookmark Hyperautomation Labs

Hyperautomation Labs posts a landing page at `https://hyperautomationlabs.co/free/{slug}`. The real content is a PDF. Its filename is sometimes the slug (`/free/repo-offer-menu` has `/repo-offer-menu.pdf`) and sometimes unrelated (`/free/january` has `/the-14-day-certificate-plan.pdf`). When the filename is unrelated, the landing page hides the link behind an email sign-up form, and the link is only revealed after the form is submitted.

This skill has two parts: resolve the link into a checked PDF with a description, then hand the result to whatever bookmarking tool the user has. Resolving never depends on a particular bookmark service.

## Part 1. Resolve
1. Get the slug. From a landing page URL, take the last path segment (`january`). From a PDF URL, you already have the PDF link, and the filename without `.pdf` is the slug to try for its landing page.
2. Read the landing page `https://hyperautomationlabs.co/free/{slug}` with WebFetch. Get the title, the description of what the PDF contains, the price (free or not), and any note about the content.
   - If you started from a PDF URL and this page does not exist (not found), carry on from the PDF alone: take the description from the PDF itself and treat the landing page as unknown. Do not guess other page addresses.
3. Find the PDF link. If you started from a PDF URL, you already have it: go to step 4. Otherwise use the first of these that works:
   1. **The page already links to a PDF**, or the slug guess `https://hyperautomationlabs.co/{slug}.pdf` returns a PDF. Use it.
   2. **Reveal it through the sign-up form** (see "Revealing a gated PDF link" below). The form is the one with an email field and a button such as "Subscribe + Send PDF".
   3. **Ask the user** to open the landing page, submit it themselves, and paste the PDF link (or its filename) from the "Your guide is ready" button. Do this if no browser or shell tool is available, or if the form fails.
4. Validate the PDF: WebFetch the PDF link and confirm it is a PDF and its title or summary matches the landing page (when the landing page is unknown, confirm it is a PDF with a clear title and summary). Stop if it fails.
   - If the PDF is not found or does not match, do NOT bookmark the PDF. Tell the user in one line which step failed, and offer to save the landing page instead with the tag "Needs Context".
5. Build the result:
   - **Link**: the PDF URL.
   - **Title**: the PDF title with "(PDF)" appended.
   - **Description**: a factual summary of the PDF, using the landing page.
   - **Note**: the landing page description and price, the landing page URL and the slug (leave out whatever is unknown), and the source "Hyperautomation Labs".
   - **Suggested tags**: 2-4 topic tags based on the content. If you can see the user's existing tags, use those with their exact spelling.

### Revealing a gated PDF link
Submitting the form signs the entered address up to the Hyperautomation AI Report newsletter and sends the guide by email; the page then shows the PDF link. Say this to the user in one line before you submit. Rules:

- **Use a placeholder address that cannot receive mail**: `bookmark@example.com` (the `example.com` domain is reserved and has no mailboxes, so no one receives the newsletter). Never use the user's real email, name or any other personal detail, and never use an address at a real domain such as `a@a.com`, which belongs to someone else. If the form rejects the placeholder, stop and ask the user which address to use.
- **Submit once per link.** Do not retry in a loop. If it fails, go to the "ask the user" option.
- **With a browser tool**: type the placeholder into the email field, click the submit button, wait for "Your guide is ready", and read the `href` of the download button. That `href` is the PDF link. Click nothing else on the page (no "Get the full library", no payment, no other signup).
- **With a shell but no browser**: send the same request the page makes, a `POST` to `https://hyperautomationlabs.co/api/lead-magnet` with JSON `{"email": "<placeholder>", "slug": "<slug>"}`. The response's `pdfUrl` is the PDF link. This is read from the page's own code and may change; if the response has no `pdfUrl`, go to the "ask the user" option.
- If the response also lists extra PDFs (`extraPdfs`), mention them in one line and bookmark only the main PDF unless the user asks for more.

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
Landing page: {link}   (leave this line out when the landing page is unknown)
