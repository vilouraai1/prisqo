# Reddit "yes" kit: from a reply to a paid 72-hour fix (HM-42)

**Drafts only. Jilsha posts and DMs herself, from her own Reddit account. Hark never posts, comments, votes or DMs.** Prepared 2026-11-29 (America/Chicago).

HM-41 finds the posts and triage drafts the first public reply. This kit covers what comes after: an owner says "yes", "how?" or "what would that cost?". It applies the lessons from `ops/research/reply-autopsy.md` §3–4:
- a small ask;
- no price or link until they ask;
- an answer they can give in one line;
- a fast reply.

## Rules
- Answer within 2 business hours of their reply, in the same place they wrote (thread or DM).
- **First public reply** (from triage): value first. No link, no price, no "I have a product", one easy question (`triage.md`).
- **Reply 2** (they said yes or asked how): three scoping questions they can answer in a line each. Still no link. A price only if they ask.
- **Price:** Jilsha picks the fee for each job. Write it as `[FEE]` here and never fill it in for her. Payment is a Stripe Payment Link or an invoice that Jilsha creates. Hark creates no Stripe object.
- **Never ask for passwords or account logins in Reddit.** Work from files they export, public pages, or a screen share Jilsha runs.
- **No outcome promises** ("more customers", "rank #1"). Promise only the deliverable they can see.
- Log every posted draft in `tracker.csv` (`posted_by_jilsha=yes`). Record `replies`, `yeses` and `revenue` only from what Jilsha reports.
- A "no" or no answer after one nudge: stop. One follow-up at most.

## Reply 2 template (any category)
```
Happy to. Three quick things so I set it up right:
1. [Q1]
2. [Q2]
3. [Q3]
Once I have those I can have a first version to you within 72 hours, and you can see it before anything goes live.
```

## Reply 3 template (they answered, or asked the price)
```
Thanks, that's enough to start. It's [FEE] for the setup, paid once you've seen the first version and it works for you. Want me to start this week?
```
(Pay-after-preview is optional. Jilsha decides per job. If she wants payment up front, swap the middle sentence for "[FEE], and I'll send a payment link.")

## By category (the six seed labels in SPEC.md §8)

### 1. small-business automations
- Q1: What tool holds this today (Google Sheets, a booking app, email)?
- Q2: What should happen, step by step, when [the trigger] happens?
- Q3: Who should get the message or reminder, and from which address?
- 72-hour fix: one working automation built on the tools they already use (for example a reminder or follow-up sequence from a Sheet or form), plus a one-page how-to.
- They see: a test run on fake data, then on one real record they pick.

### 2. website / Google Business / local SEO
- Q1: What's the website address and business name as it shows on Google?
- Q2: Which city and service do you most want to be found for?
- Q3: Is anyone else editing the site or the Google profile right now?
- 72-hour fix: a one-page audit of the public site and profile, with the 3 highest-impact fixes, and the fixes done where they can be done without their logins (copy, page text and FAQ drafts they paste in).
- They see: the audit and before/after text. The Prisqo $19 report is a later offer only after a real conversation, never a first-reply link (SPEC.md §8).

### 3. review replies
- Q1: Where are the reviews (Google, Yelp, Facebook), and roughly how many are unanswered?
- Q2: What tone fits you: warm, short, or formal?
- Q3: Anything you never want said in a reply (refund promises, staff names)?
- 72-hour fix: drafted replies to every unanswered review from the public pages, in a sheet for the owner to approve and paste, plus 5 reusable templates.
- They see: the sheet. The owner posts the replies; we don't.

### 4. spreadsheet cleanup and dashboards
- Q1: Can you share a copy of the sheet with anything private removed or replaced?
- Q2: What question should the sheet answer at a glance?
- Q3: Who updates it, and how often?
- 72-hour fix: a cleaned copy (deduped, consistent columns) plus a simple summary tab or chart that answers their question.
- They see: the cleaned copy next to their original. Their original isn't touched.

### 5. AI chatbots on existing sites
- Q1: What website platform is it on (Wix, Squarespace, WordPress, Shopify)?
- Q2: What are the 10 questions customers ask most?
- Q3: What should the bot do when it doesn't know (take a name and number, or link to a form)?
- 72-hour fix: a free-tier chatbot widget trained on their public pages and FAQ answers, shown on a test page first. It goes live only with the owner's OK. Use only a free tier; if no free tier fits, stop and tell Jilsha.
- They see: a test-page link where they can ask it questions.

### 6. Shopify / Etsy listings
- Q1: Which 5 listings matter most (links or titles)?
- Q2: Any words, claims or materials that must or must not appear?
- Q3: Do you want titles only, or titles, descriptions and tags?
- 72-hour fix: rewritten titles, descriptions and tags for those 5 listings in a sheet, for the seller to paste in.
- They see: old and new side by side.

## After a yes
1. Jilsha replies with Reply 3, and with the payment link or invoice when she's ready to bill.
2. Add a row to `tracker.csv`, or update the existing one, with `yeses` +1.
3. Make the fix with free tools only, and show the preview before anything goes live.
4. On payment, Jilsha adds the amount she received to `revenue`. Never estimate it.
5. A fix sold 3 or more times becomes a template candidate (SPEC.md §0). Flag it on the board.

## Summary
- Reply 2 and Reply 3 templates plus three scoping questions, a 72-hour fix and a visible result for each of the six seed categories.
- No price is filled in (`[FEE]` is Jilsha's), no links, no logins asked in Reddit, and no outcome promises.
- Nothing posted.

DONE
