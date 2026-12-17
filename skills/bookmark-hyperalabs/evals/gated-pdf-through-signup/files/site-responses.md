Recorded-site fixture. Parts marked (constructed) were written for this test and are not captures of the live site.

## GET https://hyperautomationlabs.co/free/january (captured from the live page on 2026-12-17, text only)
Status 200, text/html. The page has an email field and a "Subscribe + Send PDF" button. The HTML contains no .pdf link. Page text:

FREE PLAN · 5 AI CERTIFICATES · CHECKED DEC 16, 2026
5 free AI certificates you can finish before January 1
The companion to the reel. Inside: the five free courses in the order to take them (Kaggle, OpenAI Academy, Anthropic, Hugging Face, Oracle) with the link, time and what you get for each, a 15-day calendar at about 2 hours a day, and how to claim each one so it counts. Honest notes included: Anthropic gives a completion badge, OpenAI says its certificates are not certifications, and the Oracle exam is proctored and expects basic Python. Every page was checked December 16, 2026.
Join
28,000+
readers of the Hyperautomation AI Report
Get the
PDF
free
Keyword:
JANUARY
Subscribe + Send PDF
By submitting, you'll be subscribed to the
Hyperautomation AI Report
newsletter — five practical AI emails a week. Unsubscribe anytime.
Free. No spam. Unsubscribe anytime.

Page script behaviour (captured from the page's own code): the form sends POST https://hyperautomationlabs.co/api/lead-magnet with JSON {"email": ..., "slug": ...}. The reply holds pdfUrl; the page then shows a "Your guide is ready" download button. Submitting subscribes the address to the Hyperautomation AI Report newsletter.

## GET https://hyperautomationlabs.co/january.pdf
Status 404.

## POST https://hyperautomationlabs.co/api/lead-magnet
Recorded reply: see lead-magnet-response.json. (constructed: the shape comes from the page's code; the values were written for this test)

## GET https://hyperautomationlabs.co/the-14-day-certificate-plan.pdf (constructed)
Status 200, content-type application/pdf. Extracted text:

The 14-Day Certificate Plan. The five free AI courses (Kaggle, OpenAI Academy, Anthropic, Hugging Face, Oracle) in the order to take them, with the link, time and what you get for each, a day-by-day calendar at about 2 hours a day, and how to claim each certificate. Checked December 16, 2026.
