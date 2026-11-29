#!/usr/bin/env python3
"""Reddit problem-hunting engine: weekly top-3 roll-up (HM-41, see SPEC.md section 10).

Reads out/YYYY-MM-DD-triage.md for the 7 days ending --week-ending and writes
out/weekly-YYYY-MM-DD.md: up to three problems for Jilsha to pick from.
If no triage file exists in the window (triage skipped or no free model), falls
back to the code-scored hunt CSV/markdown in the same window and labels the
brief as untriaged. Python 3 stdlib only. Posts nothing.
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hunt import CT, atomic_write  # noqa: E402

LINK_RE = re.compile(r"https://www\.reddit\.com/r/[^\s)\]>`\"'|,]+")
CATEGORIES = [
    "small-business automations", "website / google business / local seo", "review replies",
    "spreadsheet cleanup and dashboards", "ai chatbots on existing sites", "shopify / etsy listings",
]
STOP = set("a an the and or of to in on for with is are was be by at it its their they them our we "
           "you your this that from as not no can cant need needs want wants how do does into "
           "about more than per has have had who what when which so but just too very".split())


def today_ct():
    return dt.datetime.now(CT).date() if CT else dt.date.today()


def field(block, names):
    for n in names:
        m = re.search(r"(?im)^[\s>*-]*\**\s*" + n + r"[^:\n]*\**\s*:\s*\**\s*(.+)$", block)
        if m:
            return m.group(1).strip().strip("*").strip()
    return ""


def norm_link(u):
    return u.rstrip(".").rstrip("/")


def kept_section(text):
    """Text before the dropped list and before the summary."""
    cut = len(text)
    for pat in (r"(?im)^#+\s*dropped", r"(?im)^\**dropped\b", r"(?im)^#+\s*summary"):
        m = re.search(pat, text)
        if m:
            cut = min(cut, m.start())
    return text[:cut]


def parse_triage(text):
    """Return (kept_posts, raw_kept_text). Each post: dict(link, category, problem, fix, reply)."""
    sec = kept_section(text)
    hits = list(LINK_RE.finditer(sec))
    posts, seen = [], set()
    for i, m in enumerate(hits):
        link = norm_link(m.group(0))
        if link in seen:
            continue
        seen.add(link)
        # A kept post's block runs from its permalink line to the next post's permalink line.
        start = sec.rfind("\n", 0, m.start()) + 1
        nxt = len(sec)
        for m2 in hits[i + 1:]:
            if norm_link(m2.group(0)) != link:
                nxt = sec.rfind("\n", 0, m2.start()) + 1
                break
        block = sec[start:nxt]
        posts.append({
            "link": link,
            "category": field(block, ["category"]).lower() or "other",
            "problem": field(block, ["problem"]),
            "fix": field(block, ["suggested fix", "fix"]),
            "reply": field(block, ["reply draft", "value-first reply", "reply"]),
        })
    return posts, sec.strip()


def tokens(s):
    return {w for w in re.findall(r"[a-z0-9']+", (s or "").lower()) if len(w) > 2 and w not in STOP}


def canon_cat(c):
    c = (c or "").lower().strip().strip("`")
    for k in CATEGORIES:
        if c and (k in c or c in k):
            return k
    return "other"


def cluster(posts, min_overlap=2):
    clusters = []
    for p in posts:
        cat = canon_cat(p["category"])
        tk = tokens(p["problem"])
        for c in clusters:
            if c["category"] == cat and len(tk & c["tokens"]) >= min_overlap:
                c["posts"].append(p)
                c["tokens"] |= tk
                break
        else:
            clusters.append({"category": cat, "tokens": set(tk), "posts": [p]})
    return clusters


def load_prescores(out_dir, day):
    path = os.path.join(out_dir, day + ".csv")
    scores = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    scores[norm_link(r["permalink"])] = int(r["prescore"])
                except (KeyError, ValueError):
                    pass
    return scores


def load_hunt_posts(out_dir, days):
    """Code-scored posts from hunt CSV files (used only when no triage exists)."""
    posts, used = [], []
    seen = set()
    for d in days:
        path = os.path.join(out_dir, d + ".csv")
        if not os.path.exists(path):
            continue
        used.append(d)
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                link = norm_link(r.get("permalink") or "")
                if not link or link in seen:
                    continue
                seen.add(link)
                try:
                    score = int(r.get("prescore") or 0)
                except ValueError:
                    score = 0
                title = (r.get("title") or "").strip()
                posts.append({
                    "link": link,
                    "category": "other",
                    "problem": title,
                    "fix": "",
                    "reply": "",
                    "day": d,
                    "prescore": score,
                    "sub": r.get("sub") or "",
                    "from_hunt": True,
                })
    return posts, used


def rank(clusters):
    def key(c):
        links = {p["link"] for p in c["posts"]}
        return (-len(links), -sum(p.get("prescore", 0) for p in c["posts"]),
                -max(int(p["day"].replace("-", "")) for p in c["posts"]))
    return sorted(clusters, key=key)


def build(out_dir, week_end):
    days = [(week_end - dt.timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    posts, skipped, missing_hunt, appendix = [], [], [], []
    for d in days:
        tpath = os.path.join(out_dir, d + "-triage.md")
        hpath = os.path.join(out_dir, d + ".md")
        if not os.path.exists(tpath):
            (skipped if os.path.exists(hpath) else missing_hunt).append(d)
            continue
        with open(tpath, encoding="utf-8") as f:
            text = f.read()
        kept, raw = parse_triage(text)
        scores = load_prescores(out_dir, d)
        for p in kept:
            p["day"] = d
            p["prescore"] = scores.get(p["link"], 0)
        posts.extend(kept)
        if kept and not any(p["problem"] for p in kept):
            appendix.append((d, raw))
    source = "triage"
    if not posts:
        hunt_posts, hunt_days = load_hunt_posts(out_dir, days)
        if hunt_posts:
            posts = hunt_posts
            source = "hunt"
            skipped = [d for d in skipped if d not in hunt_days]

    ranked = rank(cluster(posts))[:3]
    if source == "hunt":
        origin = ("the code-scored hunt files (%s to %s). Triage did not run, so these "
                  "have not passed the five checks." % (days[0], days[-1]))
    else:
        origin = "the triage files (%s to %s)." % (days[0], days[-1])
    lines = [
        "# Reddit hunt weekly brief, week ending %s" % week_end.isoformat(), "",
        "A brief for Jilsha to pick one problem from. Nothing was posted. Counts come from "
        + origin,
        "Kept posts read: %d. Problems found: %d." % (len(posts), len(rank(cluster(posts)))),
    ]
    if source == "hunt":
        lines.append("Source: code-scored top 20%% (triage skipped or missing).")
    if skipped:
        lines.append("Skipped (hunt file but no triage file): %s." % ", ".join(skipped))
    if missing_hunt:
        lines.append("No hunt or triage file: %s." % ", ".join(missing_hunt))
    lines.append("")
    if not ranked:
        lines += ["No kept problems this week.", ""]
    for i, c in enumerate(ranked, 1):
        ps = c["posts"]
        best = max(ps, key=lambda p: (p.get("prescore", 0), p["day"]))
        problem = next((p["problem"] for p in ps if p["problem"]), "(problem line not parsed)")
        fix = next((p["fix"] for p in ps if p["fix"]), "(no fix line in triage)")
        reply = best["reply"] or next((p["reply"] for p in ps if p["reply"]), "")
        links = list(dict.fromkeys(p["link"] for p in ps))
        lines += ["## %d. %s" % (i, problem), "",
                  "- category: %s" % c["category"],
                  "- posts this week: %d" % len(links)]
        lines += ["  - %s" % l for l in links]
        lines += ["- suggested 72-hour fix: %s" % fix,
                  "- strongest thread: %s" % best["link"],
                  "- reply draft for Jilsha to post herself (no link, no price): %s"
                  % (reply or "(none in triage; draft one before posting)"), ""]
    if appendix:
        lines += ["## Appendix: kept sections that did not parse cleanly", ""]
        for d, raw in appendix:
            lines += ["### %s" % d, "", raw, ""]
    lines += ["## Summary", "", "- problems listed: %d" % len(ranked),
              "- kept posts read: %d" % len(posts), "- nothing posted", "", "DONE", ""]
    return "\n".join(lines), ranked


def main(argv=None):
    a = argparse.ArgumentParser(description="Weekly top-3 problems from triage files.")
    a.add_argument("--out-dir", default="~/kiwi-work/reddit-hunt/out")
    a.add_argument("--week-ending", default=None, help="YYYY-MM-DD (default: today, America/Chicago)")
    args = a.parse_args(argv)
    out_dir = os.path.expanduser(args.out_dir)
    if not os.path.isdir(out_dir):
        print("out dir not found: %s" % out_dir, file=sys.stderr)
        return 2
    we = dt.date.fromisoformat(args.week_ending) if args.week_ending else today_ct()
    text, ranked = build(out_dir, we)
    path = os.path.join(out_dir, "weekly-%s.md" % we.isoformat())
    atomic_write(path, text)
    print("weekly %s: %d problems -> %s" % (we.isoformat(), len(ranked), path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
