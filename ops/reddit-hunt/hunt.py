#!/usr/bin/env python3
"""Reddit problem-hunting engine: scanner (HM-41, see SPEC.md).

Reads public Reddit /new.json for each sub in subs.txt, keeps posts from the
last --hours/--days window that match a pain phrase, dedupes them in SQLite,
pre-scores them, and writes the top slice to out/YYYY-MM-DD.md and .csv.

Lookback is configurable: --hours, --days, or env REDDIT_HUNT_HOURS / REDDIT_HUNT_DAYS.
The weekly runner uses 7 days. --pay-focus prefers posts where someone says they
would pay to fix the problem.

Python 3 standard library only. No API keys, no OAuth, no models.
It never posts, comments, votes or sends anything.
"""
import argparse
import csv
import datetime as dt
import io
import json
import math
import os
import re
import sqlite3
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:  # pragma: no cover - zoneinfo/tzdata missing
    CT = None

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_UA = "VilouraAI-reddit-hunt/0.1 (by /u/unused; contact vilouraai1@gmail.com)"
TOP_CAP = 25
TIMEOUT = 20
MAX_PAGES = 2

PAIN_PHRASES = [
    "is there a tool", "is there an app", "is there software", "how do i automate",
    "i'd pay for", "i would pay for", "i would pay someone", "frustrated with",
    "anyone know how to fix", "anyone know a way to", "waste hours", "wasting hours",
    "spend hours", "spending hours", "losing customers", "losing clients", "losing money",
    "looking for a tool", "looking for software", "recommend a tool", "recommend software",
    "need a better way", "need to automate", "automate this", "automate my",
    "too time consuming", "takes forever", "drowning in", "can't keep up", "cannot keep up",
    "missed calls", "missing calls", "miss calls", "no-shows", "no shows",
    "not showing up on google", "google doesn't show", "google business", "more reviews",
    "reply to reviews", "inventory nightmare", "spreadsheet", "follow up with leads",
    "follow up on leads", "overpaying for", "cheaper alternative", "what crm",
    "booking system", "scheduling system", "stuck doing", "hate doing", "manual process",
    "copy and paste", "hours a week on", "hours a day on",
]

MONEY_SIGNALS = [
    "clients", "client", "customers", "customer", "revenue", "hire", "hiring", "paying",
    "we pay", "i pay", "profit", "invoice", "invoices", "payroll", "booked", "leads",
    "ad spend", "ads", "marketing budget", "staff", "employee", "employees", "contractor",
    "booked solid", "overhead", "cash flow", "cashflow", "churn", "losing money",
    "losing customers", "losing clients", "waste hours", "wasting hours", "spend hours",
    "hours a week", "hours a day",
]
MONEY_CAP = 5

OWNER_HINTS = [
    "owner", "founder", "self-employed", "self employed", "my business", "my shop",
    "my agency", "my practice", "my restaurant", "my store", "my salon", "landlord",
    "i run a", "we run a", "sole proprietor",
]

DOLLAR_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")

# Willingness-to-pay phrases (used with --pay-focus / REDDIT_HUNT_PAY_FOCUS).
PAY_PHRASES = [
    "i'd pay for", "i would pay for", "i would pay someone", "i'll pay", "i will pay",
    "willing to pay", "happy to pay", "happily pay", "pay someone to", "paying for a",
    "paying someone", "worth paying", "budget for", "will pay for", "would pay to",
    "anyone i can pay", "paid tool", "paid app", "i'd pay someone", "id pay for",
]
PAY_BONUS = 8
CSV_COLS = ["rank", "id", "sub", "created_utc", "prescore", "pain_hits", "money_hits",
            "author", "title", "permalink"]

SCHEMA = """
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
"""


def log(msg):
    print(msg, file=sys.stderr)


# ---------- config files ----------

def read_list(path):
    """One item per line; '#' starts a comment; blank lines ignored; case-insensitive dedupe."""
    out, seen = [], set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            if line.lower().startswith("r/"):
                line = line[2:]
            if line.lower() in seen:
                continue
            seen.add(line.lower())
            out.append(line)
    return out


def load_phrases(path=None):
    path = path or os.path.join(HERE, "phrases.txt")
    if os.path.exists(path):
        items = [normalize(p) for p in read_list(path)]
        return list(dict.fromkeys(items))
    return list(dict.fromkeys(normalize(p) for p in PAIN_PHRASES))


# ---------- matching and scoring ----------

def normalize(text):
    return (text or "").replace("\u2019", "'").replace("\u2018", "'").lower()


def match_pain(text, phrases):
    t = normalize(text)
    return [p for p in phrases if p in t]


def _has_signal(t, sig):
    if " " in sig or "-" in sig:
        return sig in t
    return re.search(r"\b" + re.escape(sig) + r"\b", t) is not None


def match_money(text):
    t = normalize(text)
    return [s for s in MONEY_SIGNALS if _has_signal(t, s)]


def is_owner(title, flair):
    t = normalize(title) + " \n " + normalize(flair)
    return any(h in t for h in OWNER_HINTS)


def prescore(title, selftext, flair, phrases):
    text = (title or "") + "\n" + (selftext or "")
    pain = match_pain(text, phrases)
    money = match_money(text)
    score = 2 * len(pain)
    if DOLLAR_RE.search(text):
        score += 3
    score += min(len(money), MONEY_CAP)
    if is_owner(title, flair):
        score += 2
    return max(0, score), pain, money


def top_k(n, frac=0.2, cap=TOP_CAP):
    if n <= 0:
        return 0
    return min(cap, max(1, math.ceil(n * frac)))


# ---------- time ----------

def parse_now(value):
    if not value:
        return dt.datetime.now(dt.timezone.utc)
    v = value.strip()
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    d = dt.datetime.fromisoformat(v)
    if d.tzinfo is None:
        d = d.replace(tzinfo=CT or dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def to_ct(d):
    return d.astimezone(CT) if CT else d


# ---------- parsing ----------

def parse_listing(body):
    """Return (children_data_list, after) or raise ValueError."""
    data = json.loads(body)
    children = data.get("data", {}).get("children") if isinstance(data, dict) else None
    if not isinstance(children, list):
        raise ValueError("missing data.children")
    posts = [c.get("data", {}) for c in children if isinstance(c, dict)]
    return posts, data["data"].get("after")


def keep_post(p, now_ts, hours):
    try:
        created = float(p.get("created_utc"))
    except (TypeError, ValueError):
        return False
    if created < now_ts - hours * 3600 or created > now_ts + 300:
        return False
    if p.get("stickied") or p.get("over_18") is True:
        return False
    if p.get("removed_by_category"):
        return False
    if (p.get("title") or "").strip() in ("[removed]", "[deleted]"):
        return False
    if (p.get("selftext") or "").strip() in ("[removed]", "[deleted]"):
        return False
    if p.get("author") == "[deleted]":
        return False
    return bool(p.get("id"))


# ---------- HTTP ----------

class RedditClient:
    """Polite public-JSON client: UA header, >= sleep seconds between requests, 429/5xx backoff."""

    def __init__(self, user_agent=DEFAULT_UA, min_gap=2.0, opener=None,
                 sleep=time.sleep, monotonic=time.monotonic):
        self.ua = user_agent
        self.min_gap = float(min_gap)
        self.opener = opener or urllib.request.urlopen
        self.sleep = sleep
        self.monotonic = monotonic
        self._last = None
        self.requests = []  # Request objects sent, for tests and logging

    def _wait_gap(self):
        if self._last is not None:
            gap = self.min_gap - (self.monotonic() - self._last)
            if gap > 0:
                self.sleep(gap)

    def _once(self, url):
        self._wait_gap()
        req = urllib.request.Request(url, headers={"User-Agent": self.ua,
                                                   "Accept": "application/json"})
        self.requests.append(req)
        try:
            resp = self.opener(req, timeout=TIMEOUT)
            try:
                return 200, resp.read(), {}
            finally:
                close = getattr(resp, "close", None)
                if close:
                    close()
        except urllib.error.HTTPError as e:
            return e.code, b"", dict(e.headers or {})
        except (urllib.error.URLError, OSError) as e:
            return None, str(e).encode(), {}
        finally:
            self._last = self.monotonic()

    def get(self, url):
        """Return (status, body). status 200 = ok; anything else = skip with that reason."""
        status, body, headers = self._once(url)
        if status == 429:
            for fallback in (30, 60):
                ra = (headers or {}).get("Retry-After") or (headers or {}).get("retry-after")
                try:
                    wait = float(ra) if ra is not None else fallback
                except ValueError:
                    wait = fallback
                self.sleep(max(wait, 0))
                status, body, headers = self._once(url)
                if status != 429:
                    break
        elif status in (502, 503, 504):
            self.sleep(10)
            status, body, headers = self._once(url)
        return status, body


def fetch_sub(client, sub, now_ts, hours, limit=100, max_pages=MAX_PAGES):
    """Return (posts, error_or_None). At most max_pages requests per sub."""
    pages = max(1, int(max_pages))
    base = "https://www.reddit.com/r/%s/new.json" % urllib.parse.quote(sub)
    params = {"limit": str(limit)}
    posts = []
    for page in range(pages):
        url = base + "?" + urllib.parse.urlencode(params)
        status, body = client.get(url)
        if status != 200:
            return posts if page else [], "HTTP %s" % (status if status is not None else "error")
        try:
            items, after = parse_listing(body)
        except (ValueError, json.JSONDecodeError, AttributeError, KeyError):
            return posts if page else [], "bad JSON"
        posts.extend(items)
        if not items or not after:
            break
        try:
            oldest = min(float(p.get("created_utc") or 0) for p in items)
        except ValueError:
            break
        if oldest < now_ts - hours * 3600:
            break
        params = {"limit": str(limit), "after": after}
    return posts, None


# ---------- database ----------

def open_db(path):
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con


def pay_hits(text, phrases=None):
    return match_pain(text, phrases or PAY_PHRASES)


def process(con, sub_posts, now, hours, phrases, top_frac=0.2, pay_focus=False):
    """sub_posts: list of (sub, raw_post). Returns (candidates_count, emitted_rows)."""
    today = to_ct(now).date().isoformat()
    now_ts = now.timestamp()
    known = {r[0] for r in con.execute("SELECT id FROM posts")}
    cands, seen = [], set()
    for sub, p in sub_posts:
        if not keep_post(p, now_ts, hours):
            continue
        pid = str(p["id"])
        if pid in seen:
            continue
        seen.add(pid)
        title = p.get("title") or ""
        selftext = p.get("selftext") or ""
        flair = p.get("link_flair_text") or ""
        score, pain, money = prescore(title, selftext, flair, phrases)
        blob = title + "\n" + selftext
        pays = pay_hits(blob) if pay_focus else []
        if pay_focus:
            # Also treat pay-intent lines as pain so they can enter the candidate set.
            for ph in pays:
                if ph not in pain:
                    pain.append(ph)
            if pays:
                score += PAY_BONUS
        if pid in known:
            con.execute("UPDATE posts SET last_seen=?, prescore=?, pain_hits=?, money_hits=?, "
                        "selftext=? WHERE id=?",
                        (today, score, ",".join(pain), ",".join(money), selftext, pid))
            continue
        if not pain:
            continue
        row = {
            "id": pid, "sub": p.get("subreddit") or sub, "title": title,
            "author": p.get("author") or "", "created_utc": int(float(p["created_utc"])),
            "permalink": "https://www.reddit.com" + (p.get("permalink") or ""),
            "is_self": 1 if p.get("is_self") else 0, "flair": flair, "selftext": selftext,
            "pain_hits": ",".join(pain), "money_hits": ",".join(money), "prescore": score,
        }
        con.execute("INSERT INTO posts (id,sub,title,author,created_utc,permalink,is_self,flair,"
                    "selftext,pain_hits,money_hits,prescore,first_seen,last_seen,in_daily) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,NULL)",
                    (row["id"], row["sub"], row["title"], row["author"], row["created_utc"],
                     row["permalink"], row["is_self"], row["flair"], row["selftext"],
                     row["pain_hits"], row["money_hits"], row["prescore"], today, today))
        cands.append(row)
    cands.sort(key=lambda r: (-r["prescore"], -r["created_utc"], r["id"]))
    k = top_k(len(cands), top_frac)
    chosen = cands[:k]
    for r in chosen:
        con.execute("UPDATE posts SET in_daily=? WHERE id=?", (today, r["id"]))
    con.commit()
    return len(cands), chosen


# ---------- outputs ----------

def atomic_write(path, text):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-", suffix=os.path.splitext(path)[1])
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def excerpt(text, n=400):
    t = re.sub(r"\s+", " ", text or "").strip()
    if not t:
        return "(title only)"
    return t[:n] + ("…" if len(t) > n else "")


def render(day, now, hours, ok, skipped, n_cand, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(CSV_COLS)
    for i, r in enumerate(rows, 1):
        w.writerow([i, r["id"], r["sub"], r["created_utc"], r["prescore"], r["pain_hits"],
                    r["money_hits"], r["author"], r["title"], r["permalink"]])
    skip_txt = ", ".join("%s (%s)" % s for s in skipped) if skipped else "none"
    md = ["# Reddit hunt %s" % day, "",
          "Window: last %s hours ending %s." % (hours, to_ct(now).isoformat(timespec="minutes")),
          "Subs scanned: %d ok, %d skipped (%s)." % (ok, len(skipped), skip_txt),
          "Candidates (new, phrase-matched): %d." % n_cand,
          "Emitted (top 20%%, cap %d): %d." % (TOP_CAP, len(rows)),
          "Nothing was posted.", "", "## Posts", ""]
    if not rows:
        md += ["No candidates today.", ""]
    for i, r in enumerate(rows, 1):
        when = to_ct(dt.datetime.fromtimestamp(r["created_utc"], dt.timezone.utc))
        md += ["### %d. %s" % (i, re.sub(r"\s+", " ", r["title"]).strip()),
               "- sub: r/%s" % r["sub"],
               "- score: %d | pain: %s | money: %s" % (r["prescore"], r["pain_hits"] or "-",
                                                     r["money_hits"] or "-"),
               "- author: u/%s" % r["author"],
               "- when: %s America/Chicago" % when.strftime("%Y-%m-%d %H:%M"),
               "- link: %s" % r["permalink"],
               "- excerpt: %s" % excerpt(r["selftext"]), ""]
    return "\n".join(md), out.getvalue()


# ---------- main ----------

def _env(name):
    v = os.environ.get(name)
    return v.strip() if v and v.strip() else None


def default_hours():
    h = _env("REDDIT_HUNT_HOURS")
    if h is not None:
        return float(h)
    d = _env("REDDIT_HUNT_DAYS")
    if d is not None:
        return float(d) * 24.0
    return 24.0


def default_max_pages():
    v = _env("REDDIT_HUNT_MAX_PAGES")
    return int(v) if v is not None else MAX_PAGES


def default_pay_focus():
    v = (_env("REDDIT_HUNT_PAY_FOCUS") or "").lower()
    return v in ("1", "true", "yes", "on")


def build_args(argv=None):
    a = argparse.ArgumentParser(description="Reddit pain scan (public JSON; posts nothing).")
    a.add_argument("--subs-file", default=os.path.join(HERE, "subs.txt"))
    a.add_argument("--phrases-file", default=None)
    a.add_argument("--db", default="~/kiwi-work/reddit-hunt/hunt.db")
    a.add_argument("--out-dir", default="~/kiwi-work/reddit-hunt/out")
    a.add_argument("--hours", type=float, default=None,
                   help="lookback in hours (default 24, or REDDIT_HUNT_HOURS / REDDIT_HUNT_DAYS)")
    a.add_argument("--days", type=float, default=None,
                   help="lookback in days; used if --hours is omitted (7 = one week)")
    a.add_argument("--limit", type=int, default=100)
    a.add_argument("--sleep", type=float, default=2)
    a.add_argument("--top-frac", type=float, default=0.2)
    a.add_argument("--max-pages", type=int, default=None,
                   help="max /new.json pages per sub (default 2, or REDDIT_HUNT_MAX_PAGES)")
    a.add_argument("--pay-focus", action="store_true", default=None,
                   help="prefer posts that say they would pay to fix the problem")
    a.add_argument("--no-pay-focus", action="store_true",
                   help="disable pay-focus even if REDDIT_HUNT_PAY_FOCUS is set")
    a.add_argument("--user-agent", default=DEFAULT_UA)
    a.add_argument("--date", default=None, help="pin 'now' (ISO 8601; naive = America/Chicago)")
    a.add_argument("--dry-run", action="store_true")
    args = a.parse_args(argv)
    if args.hours is not None:
        hours = args.hours
    elif args.days is not None:
        hours = args.days * 24.0
    else:
        hours = default_hours()
    args.hours = hours
    args.max_pages = default_max_pages() if args.max_pages is None else max(1, int(args.max_pages))
    if args.no_pay_focus:
        args.pay_focus = False
    elif args.pay_focus is None:
        args.pay_focus = default_pay_focus()
    args.db = os.path.expanduser(args.db)
    args.out_dir = os.path.expanduser(args.out_dir)
    args.sleep = max(args.sleep, 2.0)
    return args


def run(args, client=None):
    try:
        subs = read_list(args.subs_file)
    except OSError as e:
        log("subs file error: %s" % e)
        return 2
    if not subs:
        log("subs file has no subreddits")
        return 2
    phrases = load_phrases(args.phrases_file)
    if args.dry_run:
        print("dry run: %d subs, %d phrases; no HTTP, nothing written" % (len(subs), len(phrases)))
        return 0
    try:
        os.makedirs(args.out_dir, exist_ok=True)
        db_dir = os.path.dirname(os.path.abspath(args.db))
        os.makedirs(db_dir, exist_ok=True)
        if not os.access(args.out_dir, os.W_OK):
            raise OSError("out dir not writable: %s" % args.out_dir)
    except OSError as e:
        log("setup error: %s" % e)
        return 2
    now = parse_now(args.date)
    client = client or RedditClient(args.user_agent, args.sleep)
    all_posts, skipped, ok = [], [], 0
    for sub in subs:
        posts, err = fetch_sub(client, sub, now.timestamp(), args.hours, args.limit,
                               max_pages=args.max_pages)
        if err:
            skipped.append((sub, err))
            log("skip r/%s: %s" % (sub, err))
            continue
        ok += 1
        all_posts.extend((sub, p) for p in posts)
    con = open_db(args.db)
    try:
        n, rows = process(con, all_posts, now, args.hours, phrases, args.top_frac,
                          pay_focus=args.pay_focus)
    finally:
        con.close()
    day = to_ct(now).date().isoformat()
    hours = int(args.hours) if args.hours == int(args.hours) else args.hours
    md, csv_text = render(day, now, hours, ok, skipped, n, rows)
    atomic_write(os.path.join(args.out_dir, day + ".md"), md)
    atomic_write(os.path.join(args.out_dir, day + ".csv"), csv_text)
    print("hunt %s: subs ok=%d skipped=%d candidates=%d emitted=%d"
          % (day, ok, len(skipped), n, len(rows)))
    return 0


def main(argv=None):
    return run(build_args(argv))


if __name__ == "__main__":
    sys.exit(main())
