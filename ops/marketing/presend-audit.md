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

## First-email addresses, live re-check (HM-55, 2026-11-29 ~12:10 PM CT)
- **All 40 first-email addresses in Plan A were found on the business's own live site.** 32 were found by a direct page fetch. The other 8 were found by a rendered or contact-page fetch.
- Every domain has an MX record (dns.google).
- **22 of the 40 are Google-hosted.** Under HM-22 Case 2 (restart with Google-hosted leads only), the other 18 wait.
- **Domain mismatches, both genuine:**
  - All Source Plumbing's email is `@allsourceplumbingtx.com`, but its site is `allsourcetxplumbing.com`.
  - Sunshine's email is `@sunshinefamilychiro.com`, but its site is `sunshinefamilychiropractic.com`.
  - Both addresses are printed on the site, and both email domains have MX.
- **Gmail addresses (Favero, Vanilla):** each practice's own site lists them. faverofamilydental.com shows the address on its contact, appointment, team, privacy and forms pages. This settles the PR #79 MX question: the address is a Gmail mailbox, and Gmail's MX is valid.
- Re-check the morning of each send.

| Business | Address | Found on | Mail host |
|---|---|---|---|
| Koala-T Heating & Air | nathan@callkhs.com | https://www.callkhs.com/ | Google |
| Prime AC & Heat | service@primeacandheat.com | https://www.primeacandheat.com/ | Google |
| FlowMo Plumbing | contactus@flowmoplumbing.com | https://flowmoplumbing.com/ | Google |
| Core Chiropractic | admin@corechiropractic.org | https://corechiropractic.org/flower-mound-chiropractor-contact-us | Google |
| Lighthouse Chiropractic | info@lighthousechiropractictx.com | https://www.lighthousechiropractictx.com/contact | Google |
| GT Family Dentistry | info@gtfamilydental.com | https://gtfamilydental.com/appointment/ | Google |
| Forward Health & Wellness | info@forwardhealthwellness.com | https://www.forwardhealthwellness.com/ | Google |
| White Lotus Dental | frontoffice@whitelotusdental.com | https://www.whitelotusdental.com/ | Google |
| Elisum Medspa | info@elisummedspa.com | https://www.elisummedspa.com/ | Google |
| novera Med SPA | info@noveramedspa.com | https://www.noveramedspa.com/ | Google |
| Flow State Chiropractic | frisco@flowstatechirotx.com | https://flowstatechirotx.com/contact-us/ | Google |
| Firm Foundation Wellness Center | drcorey@firmfoundationtx.com | https://www.firmfoundationtx.com/contact | Google |
| Top Flow Plumbing | info@topflowplumbing.com | https://topflowplumbing.com/contact-us/ | Google |
| Red Ladder Roofing | office@redladderroofing.com | https://www.redladderroofing.com/ (footer + mailto) | Google |
| 423 Roofing and Construction | george@423-roofing.com | https://423-roofing.com/ | Google |
| INSPINE Wellness | info@inspinewellness.com | https://inspinewellness.com/ | Microsoft 365 |
| Flink Family Dentistry | info@flinkfamilydentistry.com | https://www.flinkfamilydentistry.com/ | Microsoft 365 |
| Pillar Chiropractic | drrankin@pillarchirotx.com | https://pillarchirotx.com/ | Microsoft 365 |
| Renew Family Dentistry | smile@renewdentistry.com | https://www.renewdentistry.com/contact/ | Microsoft 365 |
| LV Skin Aesthetics | lv@lvskinaesthetics.com | https://lvskinaesthetics.com/ (mailto) | Microsoft 365 |
| AestheticFx | info@aestheticfx.com | https://aestheticfx.com/ | Microsoft 365 |
| Grace Chiropractic & Wellness | admin@gracechirotx.com | https://gracechirotx.com/ | Microsoft 365 |
| The Cooling King LLC | contact@thecoolingking.com | https://thecoolingking.com/ | Microsoft 365 |
| All Source Plumbing | info@allsourceplumbingtx.com | https://allsourcetxplumbing.com/contact-us/ (site domain differs from email domain) | Microsoft 365 |
| Berger Dental | bergerdental@bergerdental.com | https://bergerdental.com/contact | Microsoft 365 |
| Favero Family Dental | faverofamilydental@gmail.com | https://www.faverofamilydental.com/contact-us/ (Gmail address) | Google |
| NTX Aesthetics Medical Spa | info@ntxmedspa.com | https://ntxmedspa.com/ | Google |
| Composure Aesthetics | info@composuredfw.com | https://www.composuredfw.com/ | Google |
| Embodiment Spa Fusion | info@embodimentspafusion.com | https://www.embodimentspafusion.com/ (Location block) | Google |
| Little Smiles Dentistry | info@littlesmileslewisville.com | https://www.littlesmileslewisville.com/ | mx.littlesmileslewisville.com.cust.a.hostedemail.com |
| Leatherwood Family & Cosmetic Dentistry | smile@leatherwooddental.com | https://leatherwooddental.com/ | mx.paubox.com |
| Denton Chiropractic Center | info@dentonchiro.com | https://www.dentonchiro.com/ (mailto) | mx-01-us-east-2.prod.hydra.sophos.com |
| Denton Dental Care | marketing@mydentondental.com | https://mydentondental.com/ | Microsoft 365 |
| Medford Chiropractic | info@medfordchirotx.com | https://medfordchirotx.com/ | Microsoft 365 |
| Six One Clinic | frontdesk@sixoneclinic.com | https://sixoneclinic.com/ | Microsoft 365 |
| Vanilla Family Dentistry | vanillafamilydentistry@gmail.com | https://www.vanillafamilydentistry.com/ (Gmail address) | Google |
| Ma'Belle Med Spa | denton@mabellemedspa.com | https://www.mabellemedspa.com/ | mx01.ionos.com |
| Sunshine Family Chiropractic | info@sunshinefamilychiro.com | https://sunshinefamilychiropractic.com/ (mailto; site domain differs from email domain) | Google |
| Burgess Chiropractic | frontdesk@burgesschiro.com | https://www.burgesschiro.com/ | Microsoft 365 |
| Rooted Chiropractic & Wellness Center | contactus@therootedchirotx.com | https://www.therootedchirotx.com/ | Google |

## Copy lint (HM-56, 2026-11-29)
`python3 copy_lint.py`: **97 drafts linted, 0 flagged.** Each of the 40 first emails and 57 follow-ups in Plan A meets every rule:
- a greeting;
- 25–45 words from greeting to the question;
- exactly one question mark;
- no link and no price;
- the "reply \"no\"" opt-out;
- the Lewisville footer.

Re-run it after any draft edit.
