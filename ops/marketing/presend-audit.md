# Pre-send audit, Plan A (HM-48)

Run 2026-11-29 11:58 AM (America/Chicago) on main 6651191 with `python3 presend_audit.py` (from ops/marketing). Read-only; nothing was sent.

## Result: clean
```
97 rows; duplicates: none; blocking flags: 0
40 follow-ups wait on their first email being logged sent
```
- 97 rows: 40 first emails and 57 follow-ups.
- Every row resolves to its draft and an address.
- None of the addresses is on `do-not-email.md`.
- No address is scheduled twice for the same send type.
- No first email is already logged as sent.
- No bounce or reject in `sent-log.md` for any scheduled address.
- **Mon 2026-11-30 (5 follow-ups, `followups-9.md` #1 to #5):** each first email is logged sent, with no bounce. The addresses are info@irvingdds.com, info@valleyranchdental.com, drdawnhill@irvingtxchiro.com, clinic@irvinginjurycenter.com and info@kairosaestheticmedicine.com.
- The 40 follow-ups in `followups-11.md` and `followups-13.md` wait until their first emails are logged sent (expected: those first emails are still in the future).

## Limits
- It checks files only. It can't see the inbox, so do the daily Inbox, Spam and All Mail check for replies and "no" answers before sending.
- The 11-24 bounce read (Decision 5) still gates cold first emails.
- A "sent" match is a text match on the sent-log line for that address.

## Use
Run it before each send day, after logging the previous day's sends. Any BLOCK line means skip that send and fix the file first.

## Reply-1 fact check (HM-50, 2026-11-29)
`python3 reply1_check.py`: **57 Reply-1 Gemini lists checked, 0 mismatches.** Each list matches the question, the Nov 13, 2026 date, and the names and order in `data/ai-answers.json`. "Named with X" lists leave X out. All 57 businesses in `send-master.md` have a per-lead Reply 1. Re-run it after editing any reply file or the data.

## Reply links and price (HM-51, 2026-11-29 ~12:00 PM CT)
- **Links:** 54 unique prisqo.vilouraai.com URLs in `replies-variant-a-1.md`, `-a-2.md` and `replies-leads-8.md`. All return HTTP 200.
- **Free-check prefills:** 52 links use only form-supported values, 7 categories and 7 cities, all present in `free-check.html`. For the 51 Reply 1s that pair a Gemini question with a free-check link, the link's category and city match that question in `data/ai-answers.json`. 0 mismatches.
- **Reply 2 vs live /pricing:**
  - $19 one-time, 6 buyer-style questions, 0–100 score, who AI names instead, cited sources, every prompt and answer: all match.
  - The live page shows the 14-day refund ("email us within 14 days and we'll refund you in full"), which Reply 2's refund sentence matches.
  - The `JILSHA-APPROVE` marker on that line is still open (Decision 3). If she drops the refund, remove it from Reply 2 the same day.
- The live free-check answer was checked in HM-52 (below).

## Live free-check vs Reply 1 (HM-52, 2026-11-29 ~12:03 PM CT)
- `free-check.js` looks up the snapshot in `/data/ai-answers.json` by the prefilled `category` and `city`.
- `https://prisqo.vilouraai.com/data/ai-answers.json` is **byte-identical** to the repo `data/ai-answers.json` (`cmp` clean), which HM-50 checked the 57 Reply 1 lists against. So each Reply 1 link shows the list the reply quotes.
- Re-run if `data/ai-answers.json` changes: `curl -s https://prisqo.vilouraai.com/data/ai-answers.json | cmp - ../../data/ai-answers.json`
