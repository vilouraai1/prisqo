# Reddit problem-hunting engine — specification

Self-contained build spec for Hark. Read this file end to end before writing code. Do not invent behavior that is not here. This document is the source of truth for **HM-41**.

Nothing in this work is posted, emailed, or submitted to Reddit or to any business. Jilsha posts any reply herself, from her own Reddit account, after she reviews a draft.

## 0. Why this exists

VilouraAI (vilouraai.com) and Prisqo (prisqo.vilouraai.com, a $19 one-time "Does AI recommend your business?" report) need a first paying customer. Cold email is already in motion and is not this task. Jilsha approved a second channel on 2026-11-29: a Reddit **problem-hunting** engine that finds business pains people would pay to fix, then offers the fix as a service *before* we build a product.

The loop:

1. Every day around 6:00 AM America/Chicago, a plain Python script on Jilsha's Mac scans public Reddit JSON for the last 24 hours across a configurable list of business subreddits.
2. Code (no models, no tokens, no API keys) matches pain phrases, dedupes in SQLite, pre-scores posts, and writes the top 20% to a daily markdown and CSV.
3. A free Mac model (kdispatch only) triages that short list with five hard checks. Keep a problem only if all five pass.
4. Once a week, a second script rolls the week's kept problems into a top-3 brief with evidence links, for Jilsha to pick one.
5. Kiwi (or Hark, in a later docs PR) drafts a value-first Reddit reply. Jilsha posts it herself. We never post for her. Track replies, yeses, and revenue. After two weeks, keep the two or three categories that convert. A fix that sells three or more times can become a VilouraAI template or product.

This PR only adds the spec and the board item. **You (Hark) implement the code** in a follow-up PR on branch `hark-hm-41`. That follow-up is a code PR and will go through a free-worker review. It will not auto-merge.

## 1. Hard rules (never break)

- No spend. No paid APIs, no paid helpers, no Upgrade clicks, no Stripe, no `prisqo-report-engine`.
- Never print keys or tokens. This scanner uses **no API keys and no OAuth**. Public JSON only.
- Python 3 standard library only for `hunt.py` and `weekly.py`. No `requests`, no `praw`, no pip installs.
- Never post to Reddit, never comment, never vote, never send a message, never create an account from this code.
- Reply drafts are value-first. No ad-like links (no prisqo.vilouraai.com, no vilouraai.com, no checkout, no "here's my tool"). No invented stats, no review quotes, no client counts, no outcome promises. Jilsha chooses any fee; do not put a price in the first draft unless a later board item says so.
- Agents never email, call, or submit forms to a real business.
- Do not touch a root `.gitignore` or any file outside `ops/` in the implementation PR if you can help it. Runtime data does **not** live in the repo (see paths below), so you should not need a root ignore file. If you must ignore something, keep it under `ops/reddit-hunt/` only.
- Tests must not hit the network. Mock HTTP.
- Do not load or start the launchd job yourself. Ship the plist and install steps; a human loads it later.

## 2. Who and where

- Owner: Jilsha Jose, timezone America/Chicago (CST in winter, CDT in summer).
- Hark project: https://hark.com/project/961127a6-2e1a-4511-8c30-1d25c7371f7e
- Repo: `vilouraai1/prisqo`. Code and docs for this engine live under `ops/reddit-hunt/`.
- Jilsha's Mac (factory): machineId `1c773bed-0a4d-454a-9fa4-8a85427a8236`, herdr workspace `factory`, `~/kiwi-work/factory`. Dispatch free models with `kdispatch route|fan|auto <id>` or `kdispatch <agent> <id>`. Agents include fx-codex, fx-pi1, fx-pi2, fx-groq (tiny only), fx-gemini, fx-cf (explicit, short).
- Runtime data on the Mac (create the directories if missing; never commit them):

```
~/kiwi-work/reddit-hunt/
  hunt.db
  out/YYYY-MM-DD.md
  out/YYYY-MM-DD.csv
  out/YYYY-MM-DD-triage.md
  out/weekly-YYYY-MM-DD.md
  logs/hunt.stdout.log
  logs/hunt.stderr.log
```

Default paths may be overridden with flags. In tests, use a temp directory.

## 3. Files to ship in the implementation PR

All of these go under `ops/reddit-hunt/` (plus `ops/replies/HM-41.md` and the board claim as required by the Hark playbook):

| File | Role |
|------|------|
| `SPEC.md` | This file; already on main after the docs PR merges. Do not rewrite it unless you find a real contradiction; note any needed fix in the reply file. |
| `hunt.py` | Daily scanner. You write this. |
| `weekly.py` | Weekly top-3 roll-up. You write this. |
| `triage.md` | Prompt template for free Mac models. Copy and complete from section 9 of this spec. |
| `subs.txt` | One subreddit name per line, no `r/` prefix, `#` comments allowed, blank lines ignored. Seed from section 6. |
| `phrases.txt` | Optional. If present, hunt.py loads pain phrases from here (one phrase per line, `#` comments allowed). If absent, use the built-in list in section 7. |
| `com.vilouraai.reddit-hunt.plist` | launchd agent, 6:00 AM local time, intended for a Mac set to America/Chicago. |
| `run_daily.sh` | Thin bash wrapper the plist calls. |
| `tracker.csv` | Header may already exist from the docs PR. Keep the exact columns in section 11. Do not invent rows. |
| `tests/test_hunt.py` | unittest, no network. |
| `tests/test_weekly.py` | unittest, no network. |
| `tests/fixtures/listing.json` | A small, fake Reddit `/new.json` body. |
| `ops/replies/HM-41.md` | Work log; end with `## Summary` and `DONE`. |

Claim the board item in the same PR: move HM-41 from `## Next` to `## Doing`, set `status: doing` and `owner: hark`, branch `hark-hm-41`. Open one non-draft PR to `main` and comment `ready`.

## 4. Pipeline

```
launchd 6:00 AM CT
    -> run_daily.sh
        -> hunt.py          # HTTP + SQLite + score; no models
        -> (Monday only) weekly.py
kdispatch (separate, not inside launchd)
    -> free model + triage.md + that day's out/YYYY-MM-DD.md
    -> writes out/YYYY-MM-DD-triage.md
```

launchd must not call kdispatch or any model. A hung or missing model must not block tomorrow's scan. Kiwi (or a later factory job) runs triage after the daily file exists.

## 4a. Schedule update (2026-11-29)

Jilsha asked for a weekly run, not a daily 6:00 AM scan: every Monday at 6:00 PM America/Chicago, with a 7-day lookback, focused on problems people say they would pay to fix.

- `run_weekly.sh` is the launchd entry point. `run_daily.sh` now execs that script so a stale 6:00 AM job cannot keep a daily cadence.
- `hunt.py` lookback is set with `--hours`, `--days`, or `REDDIT_HUNT_HOURS` / `REDDIT_HUNT_DAYS`. The weekly runner passes `--days` equivalent `--hours 168`.
- `--pay-focus` (or `REDDIT_HUNT_PAY_FOCUS`) boosts posts that say they would pay for a fix.
- `--max-pages` (weekly default 8) lets a 7-day window page further than the original 2-page cap, still at 2 seconds between requests.
- After the scan, `run_weekly.sh` tries a free factory agent via `kdispatch route summary` and writes `out/YYYY-MM-DD-triage.md`. If no agent is idle, triage is skipped and `weekly.py` uses the code-scored top 20%.
- The plist uses `StartCalendarInterval` `Weekday=1` (Monday), `Hour=18`, `Minute=0`. The Mac must stay on America/Chicago. Do not use a daily 6:00 AM interval.

## 5. `hunt.py` — behavior

### 5.1 CLI

```
python3 ops/reddit-hunt/hunt.py \
  --subs-file ops/reddit-hunt/subs.txt \
  --db ~/kiwi-work/reddit-hunt/hunt.db \
  --out-dir ~/kiwi-work/reddit-hunt/out \
  --hours 24 \
  --limit 100 \
  --sleep 2 \
  --top-frac 0.2 \
  --user-agent "VilouraAI-reddit-hunt/0.1 (by /u/unused; contact vilouraai1@gmail.com)"
```

Defaults should match the flags above, except `--db` and `--out-dir` should default to `~/kiwi-work/reddit-hunt/hunt.db` and `~/kiwi-work/reddit-hunt/out`, expanding `~`. `--date` may pin the "now" timestamp (ISO 8601, America/Chicago or UTC with a `Z`) so tests and reruns are stable. `--dry-run` still writes nothing and makes no HTTP calls; it only checks that the subs file parses.

Exit 0 on success even if some subs returned 404/403/429 and were skipped (log them). Exit non-zero only for a broken setup (missing subs file, unwritable out dir, or a bug).

### 5.2 HTTP

- Fetch `https://www.reddit.com/r/<sub>/new.json?limit=100`. If the oldest post on that page is still within the time window, you may request **one** extra page with `after=<fullname>` (cap: 2 requests per sub). Do not paginate further.
- Use `urllib.request` (or `urllib` + `http.client`). Set a timeout of 20 seconds.
- Always send header `User-Agent` with the value above (configurable). Reddit rejects the default Python-urllib User-Agent.
- Also send `Accept: application/json`.
- Sleep **at least 2 seconds between requests**, measured with `time.monotonic`. The sleep applies across subs, including retries.
- On HTTP 429: read `Retry-After` if it is a number of seconds; otherwise wait 30 seconds, retry once; if it still 429s, wait 60 seconds, retry once more; then skip that sub and log it. Never tight-loop.
- On 502/503/504: wait 10 seconds, retry once, then skip that sub.
- On 404 or 403: skip that sub, log the name and status, continue. Subreddit names go stale; the run must not die.
- On invalid JSON or a missing `data.children` list: skip that sub, log, continue.
- No cookies, no auth headers, no proxy env hacks.

### 5.3 Parse and window

Each child is a post. Use `data.id` (without the `t3_` prefix is fine; store a single canonical form and be consistent; prefer the raw `id` field) as the dedupe key.

Keep a post if:

- `created_utc` is within the last `--hours` (default 24) relative to `--date` or now, **and**
- it is not stickied, **and**
- `over_18` is not true, **and**
- it is not marked removed or deleted (`removed_by_category` empty; title/selftext not `[removed]` / `[deleted]`), **and**
- author is not `[deleted]`.

Include both self posts and link posts. Use `title` plus `selftext` as the text to match. If `selftext` is missing, match title only.

Permalink: `https://www.reddit.com` + `permalink` (permalink already starts with `/r/...`).

### 5.4 Pain-phrase matching

Case-insensitive. Treat curly apostrophes as ASCII `'` before matching. A post is a **candidate** if at least one phrase appears in title or selftext.

Match as case-insensitive substrings, not regex, unless the phrase itself contains a documented regex (none of the seed phrases do). Shorter phrases like `hire` belong in money signals, not in this list, so we do not flood the candidate set.

### 5.5 Money signals and pre-score

Score only candidates. Integer score, minimum 0.

```
prescore =
    (2 * distinct_pain_phrase_hits) +
    (3 if any dollar-amount regex hits in title or selftext else 0) +
    (1 for each distinct money-signal word/phrase that hits, cap 5) +
    (2 if the title or flair looks like an owner/operator, else 0)
```

Dollar-amount regex: a dollar sign, optional space, then digits (commas and decimals allowed). Write this in code; do not document invented examples with other prices here.

Money-signal words/phrases (case-insensitive whole words where that matters, substrings for multi-word phrases):

`clients`, `client`, `customers`, `customer`, `revenue`, `hire`, `hiring`, `paying`, `we pay`, `i pay`, `profit`, `invoice`, `invoices`, `payroll`, `booked`, `leads`, `ad spend`, `ads`, `marketing budget`, `staff`, `employee`, `employees`, `contractor`, `booked solid`, `overhead`, `cash flow`, `cashflow`, `churn`, `losing money`, `losing customers`, `losing clients`, `waste hours`, `wasting hours`, `spend hours`, `hours a week`, `hours a day`.

Owner/operator hint (the +2): title or `link_flair_text` contains any of: `owner`, `founder`, `self-employed`, `self employed`, `my business`, `my shop`, `my agency`, `my practice`, `my restaurant`, `my store`, `my salon`, `landlord`, `i run a`, `we run a`, `sole proprietor`.

Do not use Reddit upvotes or comment counts in the score. Fresh 24-hour posts are usually near zero, so those numbers would just reward older-in-the-window posts.

### 5.6 SQLite dedupe

Schema (create if not exists):

```sql
CREATE TABLE IF NOT EXISTS posts (
  id TEXT PRIMARY KEY,
  sub TEXT NOT NULL,
  title TEXT NOT NULL,
  author TEXT,
  created_utc INTEGER NOT NULL,
  permalink TEXT NOT NULL,
  is_self INTEGER,
  flair TEXT,
  selftext TEXT,
  pain_hits TEXT,
  money_hits TEXT,
  prescore INTEGER NOT NULL,
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  in_daily TEXT
);

CREATE INDEX IF NOT EXISTS idx_posts_created ON posts(created_utc);
CREATE INDEX IF NOT EXISTS idx_posts_daily ON posts(in_daily);
```

- `pain_hits` / `money_hits`: comma-separated matched phrases, for later debugging.
- `first_seen` / `last_seen` / `in_daily`: ISO dates `YYYY-MM-DD` in America/Chicago.
- Dedupe rule: **a post id is emitted at most once, ever.** If the row already exists when today's run starts, it is not a candidate for today's file. Re-fetches of a known id only update `last_seen` (and may refresh score/hits/text). They do not re-enter the daily ranking.
- Today's candidates = posts that passed the phrase filter in this run, are in the time window, and are **new inserts** (the id was not in the table at the start of the run).
- After you choose the top slice, set `in_daily` to today's date on those rows. Candidates that did not make the cut stay `in_daily` NULL, but they remain in the table, so later runs will not emit them either.

### 5.7 Top 20%

Let `n` be the number of eligible candidates today.

- If `n == 0`, write both output files with a header and a one-line "no candidates" note. Exit 0.
- `k = max(1, ceil(n * top_frac))` with default `top_frac = 0.2`.
- Cap `k` at 25 so triage stays cheap. (If you change the cap, say so in the reply file.)
- Sort by `prescore` descending, then `created_utc` descending, then `id` ascending. Take the first `k`.

### 5.8 Daily outputs

Write both files atomically (write to a temp file in the same directory, then `os.replace`).

`out/YYYY-MM-DD.csv` columns, exactly:

```
rank,id,sub,created_utc,prescore,pain_hits,money_hits,author,title,permalink
```

`out/YYYY-MM-DD.md` structure:

```markdown
# Reddit hunt YYYY-MM-DD

Window: last 24 hours ending <ISO timestamp, America/Chicago>.
Subs scanned: <n_ok> ok, <n_skip> skipped (<names and reasons>).
Candidates (new, phrase-matched): <n>.
Emitted (top 20%, cap 25): <k>.
Nothing was posted.

## Posts

### 1. <title>
- sub: r/<sub>
- score: <prescore> | pain: <...> | money: <...>
- author: u/<author>
- when: <YYYY-MM-DD HH:MM America/Chicago>
- link: https://www.reddit.com/r/...
- excerpt: <first ~400 characters of selftext, single line breaks collapsed; or "(title only)">

...
```

No `Subject:` lines. Do not include dollar-amount examples in the markdown beyond whatever text the post itself already contains (copy excerpt verbatim, then collapse whitespace). The daily file is a working list, not a claim about VilouraAI results.

## 6. Seed subreddit list (`subs.txt`)

Configurable. One name per line, no `r/` prefix. Scan is case-insensitive on Reddit; write the usual public spelling. Names go stale: 404/403 is a skip, not a crash.

Ship these 40 unique names in `subs.txt` (dedupe case-insensitively if the file is edited later). They are starting hypotheses, not a claim that every sub is active or well-moderated. Skip employee-only or purely consumer-advice subs (for example `legaladvice`, `personalfinance`).

```
smallbusiness
Entrepreneur
freelance
shopify
Etsy
EtsySellers
realestate
Landlord
realtors
PropertyManagement
AirBnBHosts
AirBnB
restaurantowners
SaaS
agency
agencylife
nonprofit
sweatystartup
ecommerce
marketing
smallbusinessuk
plumbing
HVAC
lawncare
photography
bookkeeping
accounting
msp
Dentistry
SEO
ppc
startups
web_design
wordpress
sales
consulting
Contractors
Roofing
electricians
juststart
```

If you drop or add names, keep the count in the 30–50 range and list the final set in `ops/replies/HM-41.md`.

## 7. Seed pain phrases

Built-in list (and the default `phrases.txt` if you add that file):

- is there a tool
- is there an app
- is there software
- how do i automate
- how do I automate
- i'd pay for
- i would pay for
- i would pay someone
- frustrated with
- anyone know how to fix
- anyone know a way to
- waste hours
- wasting hours
- spend hours
- spending hours
- losing customers
- losing clients
- losing money
- looking for a tool
- looking for software
- recommend a tool
- recommend software
- need a better way
- need to automate
- automate this
- automate my
- too time consuming
- takes forever
- drowning in
- can't keep up
- cannot keep up
- missed calls
- missing calls
- miss calls
- no-shows
- no shows
- not showing up on google
- google doesn't show
- google business
- more reviews
- reply to reviews
- inventory nightmare
- spreadsheet
- follow up with leads
- follow up on leads
- overpaying for
- cheaper alternative
- what crm
- booking system
- scheduling system
- stuck doing
- hate doing
- manual process
- copy and paste
- hours a week on
- hours a day on

When writing `phrases.txt`, you can keep a single lowercase "how do i automate" because matching is case-insensitive. The two casings above are the same phrase.

## 8. Seed categories (hypotheses to test, not proven winners)

Use these labels in triage and in `tracker.csv`. A post can have one primary category. If none fit, use `other` and say so; do not invent a seventh official category in week one.

1. `small-business automations` — booking, follow-ups, invoicing, intake, reminders, "hours a week on X".
2. `website / Google Business / local SEO` — visibility, Google profile, "does AI recommend us", site not found. **Prisqo fits here.** The $19 report is an allowed later offer only after a real conversation, never as a first Reddit reply link.
3. `review replies` — responding to Google/Yelp reviews at scale.
4. `spreadsheet cleanup and dashboards` — messy sheets, reporting, cleaning lists.
5. `AI chatbots on existing sites` — a bot on a site they already have, not a new website rebuild.
6. `Shopify / Etsy listings` — titles, descriptions, tags, bulk listing help.

After two weeks of tracked posts, keep the two or three categories that actually get replies or yeses. That keep/drop is a later board item, not this build.

## 9. `triage.md` — prompt template for free Mac models

Create `ops/reddit-hunt/triage.md` with the following prompt. Placeholders in ALL_CAPS are filled by the human or by a tiny helper when kdispatch is run; hunt.py itself does not call the model.

````
You are triaging Reddit business-pain posts for VilouraAI. Goal: find problems a business would pay to fix, that we can deliver in 72 hours or less with bots and free models, before we build a product.

Hard rules:
- Use only the posts in the attached daily file. Do not invent posts, quotes, or numbers.
- Keep a post only if ALL FIVE checks pass. If any check fails or is unknown, drop it and say which check failed.
- Do not draft a public Reddit comment that contains a link, a price, a pitch for Prisqo, or a claim about results we have not delivered.
- Do not recommend spending money or using a paid API.
- Write evidence as a short quote from the post plus the permalink already in the daily file.

The five checks (all required):
1. Buyer already pays for help. Evidence they hire, use paid tools, have staff, or clearly spend money to run the business. A hobbyist who wants a free tip fails this check.
2. Poster owns (or clearly runs) a business and is losing time or money. An employee rant, a student project, or a "what career should I pick" post fails.
3. We can deliver a fix in 72 hours or less with bots and free models, without touching anyone's production billing and without new paid infrastructure. If it needs a custom build longer than 72 hours, drop it.
4. The result is visible. The owner can see or verify the outcome (a working draft, a cleaned file, a live proof, a before/after they can check).
5. The fix repeats as a template. We could do this again for a similar business without starting from zero.

Seed categories (pick one primary, or other): small-business automations; website / Google Business / local SEO; review replies; spreadsheet cleanup and dashboards; AI chatbots on existing sites; Shopify / Etsy listings.

For each kept post, write:
- permalink
- category
- problem in one sentence
- the five checks, each PASS with a one-line evidence quote, or do not keep the post
- a value-first reply draft for Jilsha to post herself: helpful, specific to their problem, no link, no price, no "I have a product", offer to set the fix up this week, one easy question, short
- a one-line suggested fix (what we would actually do in 72 hours)

Then list dropped posts, one line each: permalink, failed check, reason.

End with:
## Summary
- kept: N
- dropped: N
- categories of kept posts
DONE

Attached daily file: DATE_FILE
````

When you (or Kiwi) run triage, attach `~/kiwi-work/reddit-hunt/out/YYYY-MM-DD.md` and write the model output to `~/kiwi-work/reddit-hunt/out/YYYY-MM-DD-triage.md`. Save findings as the model goes; the output must include `## Summary` and `DONE`.

## 10. `weekly.py`

```
python3 ops/reddit-hunt/weekly.py \
  --out-dir ~/kiwi-work/reddit-hunt/out \
  --week-ending YYYY-MM-DD
```

If `--week-ending` is omitted, use today's date in America/Chicago. The window is that date and the six previous calendar days (7 days total).

Read every `out/YYYY-MM-DD-triage.md` in the window. If a day has a hunt file but no triage file, skip that day and say so in the roll-up; do not invent kept posts from the raw hunt file.

Parse kept posts from the triage files in a tolerant way: look for permalinks and the "problem in one sentence" / category lines. If the format is too messy to parse, copy the kept-section text into an appendix and still try to count permalinks (`https://www.reddit.com/r/`).

Rank **problems**, not individual posts. Cluster loosely: same category plus shared keywords in the problem sentence (simple token overlap is enough; no extra libraries). Score a cluster by: number of distinct posts, then sum of any prescores you can read, then newest date.

Emit `out/weekly-YYYY-MM-DD.md` (the week-ending date) with exactly three problems if at least three clusters exist, or fewer if that is all the triage kept. Each of the three includes:

- category
- one-sentence problem
- how many posts this week, with permalinks (evidence)
- a suggested 72-hour fix (quoted from triage when present)
- a single value-first reply draft Jilsha could post on the strongest thread (no link, no price)

Header must say this is a brief for Jilsha to pick from, that nothing was posted, and that counts come only from the triage files.

Do not update `tracker.csv` automatically. Tracker rows are added when Jilsha actually posts, or when Kiwi logs a draft she approved.

## 11. `tracker.csv`

Path in the repo: `ops/reddit-hunt/tracker.csv`. Exact header, in this order:

```
date,sub,category,post_url,problem,draft_reply,posted_by_jilsha,replies,yeses,revenue
```

- `date`: America/Chicago date the draft was logged (`YYYY-MM-DD`).
- `sub`: subreddit name without `r/`.
- `category`: one of the six seed labels, or `other`.
- `post_url`: full permalink.
- `problem`: short text; quote CSV-safely.
- `draft_reply`: the text Jilsha was given.
- `posted_by_jilsha`: `yes` or `no`.
- `replies`: integer, only what Jilsha reports; default 0; never guess.
- `yeses`: integer, only what Jilsha reports; default 0; never guess.
- `revenue`: integer or decimal dollars she reports, or `0`. Never invent a figure. This column name is `revenue`, not a displayed dollar example.

The docs PR may already contain a header-only file. Do not add sample rows.

## 12. launchd plist and `run_daily.sh`

Ship `ops/reddit-hunt/com.vilouraai.reddit-hunt.plist` as a **template** with placeholders, plus comments at the top of `run_daily.sh` explaining install. Do not run `launchctl`.

Requirements:

- `Label`: `com.vilouraai.reddit-hunt`
- `StartCalendarInterval`: `Hour` 6, `Minute` 0 (local time). The Mac must use America/Chicago so this is 6:00 AM CT, including CST/CDT shifts. State that in a comment in `run_daily.sh`.
- `ProgramArguments`: `/bin/bash`, then the installed path of `run_daily.sh`.
- `WorkingDirectory`: the local prisqo checkout (placeholder like `REPLACE_WITH_PRISQO_CHECKOUT`).
- `StandardOutPath` / `StandardErrorPath`: `~/kiwi-work/reddit-hunt/logs/hunt.stdout.log` and `hunt.stderr.log` (plist cannot expand `~`; use `/Users/adhi/kiwi-work/reddit-hunt/logs/...` as the default Mac path, and say it must be edited if the home path differs).
- `RunAtLoad`: false
- `Nice`: 10 or similar, so the job stays polite on a 16 GB Mac. Do not add memory-heavy work.

`run_daily.sh`:

- `set -euo pipefail`
- Create `~/kiwi-work/reddit-hunt/out` and `logs` if missing.
- Run `python3 "$CHECKOUT/ops/reddit-hunt/hunt.py"` with explicit `--db` and `--out-dir` under `~/kiwi-work/reddit-hunt`.
- If the local day of week in America/Chicago is Monday, also run `weekly.py --week-ending` today's date.
- Append a one-line status to the stdout log: timestamp, candidates/emitted if you can read them, or just exit code.
- Never call kdispatch, curl to Slack, or git commit.

Install notes (in the reply file and as comments, not as a running command): copy or symlink the plist to `~/Library/LaunchAgents/com.vilouraai.reddit-hunt.plist` after filling placeholders, then a human runs `launchctl load` later.

## 13. Tests (required)

`python3 -m unittest discover -s ops/reddit-hunt/tests` must pass with no network.

Minimum coverage:

1. Parse a fixture `listing.json` with a mix of in-window and old posts, one stickied, one NSFW, one already in a fake SQLite db.
2. Phrase matching is case-insensitive and treats a curly apostrophe like `'`.
3. Pre-score: a post with two pain phrases and a money-signal word scores higher than a post with one pain phrase and no money signal. Assert exact scores for two or three fixture posts so the formula cannot drift silently.
4. Top 20%: for 10 eligible candidates, `k` is 2; for 1 candidate, `k` is 1; cap at 25 if you feed more than 125.
5. Dedupe: running twice on the same fixture does not emit the same id again.
6. HTTP 429: a fake opener or patched `urlopen` returns 429 then 200; the client sleeps (patch `time.sleep`) and does not crash. A repeated 429 skips the sub.
7. The User-Agent header is set on every request.
8. Rate limit: two requests are separated by at least the `--sleep` value (patch sleep and/or monotonic).
9. 404 on a sub is a skip, and other subs still scan.
10. `weekly.py` with two triage fixtures picks at most three problems and lists only permalinks that appear in those fixtures.

Do not call live Reddit in tests or in a "smoke" default. A maintainer can run hunt.py by hand later.

## 14. Out of scope for HM-41

- Posting, scheduling, or automating Reddit accounts.
- Building a product or landing page for any found problem.
- Changing cold-email drafts, send calendars, Stripe, or the report engine.
- Running the scanner on a schedule (shipping the plist is in scope; loading it is not).
- Messaging Jilsha. The weekly file is the brief; Kiwi decides when to show it.

## 15. Suggested implementation order

1. Fixture + parser + scorer + SQLite + output writers, all tested offline.
2. HTTP client with sleep, User-Agent, and 429 handling, tested with a fake opener.
3. `hunt.py` CLI wiring and `subs.txt` / `phrases.txt`.
4. `triage.md` from section 9.
5. `weekly.py` + tests.
6. `run_daily.sh` and the plist template.
7. `ops/replies/HM-41.md` with the final sub list, how to run tests, and `## Summary` / `DONE`.
8. PR to `main`, comment `ready`.

## 16. Context the models usually lack

- Board pick rule: first `## Next` row with `lane: hark` or `both`, `blocked_on: none`, and no Hark item already in `## Doing`. Claim in the same work PR.
- Playbook: `ops/playbooks/hark.md`. Hard rules also live in `ops/kiwi-handoff.md` and `ops/board/SYSTEM.md`.
- WIP limit is 1 for Hark. If another Hark PR is already in flight for a different item, finish or wait; do not open a second Doing item.
- Open work that is **not** this task: PR #85 (HM-38, `make_report.py`, needs a free code review), PR #87 (HM-40, failed docs checks). This item is HM-41 so those IDs stay clear. PR #86 (agency leads) merged to main as `a787b0e` without a board row; #87 logs it as HM-39.
- Free first: no paid helper for the implementation or its review.
- Mo's Hark account, `~/trading`, and Oracle agents are off limits. Never `pkill -f openbot-cli`.
