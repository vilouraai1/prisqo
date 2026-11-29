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
