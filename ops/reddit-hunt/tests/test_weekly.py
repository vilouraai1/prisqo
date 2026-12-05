import os, shutil, sys, tempfile, unittest, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import weekly  # noqa: E402

T1 = """# Triage 2026-11-23
### 1. Missed calls
- permalink: https://www.reddit.com/r/HVAC/comments/t1a/missed_calls/
- category: small-business automations
- problem: HVAC owner misses after-hours calls and loses jobs.
- reply draft: That sounds rough. A simple after-hours text-back can catch most of these. Want a hand setting one up this week?
- suggested fix: missed-call text-back on their existing number
### 2. Reviews
- permalink: https://www.reddit.com/r/Dentistry/comments/t1b/reviews/
- category: review replies
- problem: Dental office owner has no time to reply to Google reviews.
- suggested fix: weekly drafted review replies for approval

## Dropped
- https://www.reddit.com/r/SaaS/comments/drop1/x/ | check 2 | employee rant

## Summary
- kept: 2
DONE
"""
T2 = """# Triage 2026-11-25
### 1. Calls
- permalink: https://www.reddit.com/r/plumbing/comments/t2a/calls/
- category: small-business automations
- problem: Plumbing owner misses calls while on jobs and loses customers.
- suggested fix: text-back when a call is missed
### 2. Sheet
- permalink: https://www.reddit.com/r/bookkeeping/comments/t2b/sheet/
- category: spreadsheet cleanup and dashboards
- problem: Bookkeeper drowning in a messy client spreadsheet each month.
### 3. Etsy
- permalink: https://www.reddit.com/r/EtsySellers/comments/t2c/etsy/
- category: Shopify / Etsy listings
- problem: Etsy seller rewrites listing titles by hand.
## Dropped
- https://www.reddit.com/r/SaaS/comments/drop2/y/ | check 1 | hobbyist
## Summary
DONE
"""


class TestWeekly(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        for day, t in (("2026-11-23", T1), ("2026-11-25", T2)):
            with open(os.path.join(self.d, day + "-triage.md"), "w") as f:
                f.write(t)
        with open(os.path.join(self.d, "2026-11-27.md"), "w") as f:
            f.write("# Reddit hunt 2026-11-27\n")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_top3_only_fixture_links(self):
        text, ranked = weekly.build(self.d, dt.date(2026, 11, 29))
        self.assertLessEqual(len(ranked), 3)
        self.assertEqual(len(ranked), 3)
        links = set(weekly.LINK_RE.findall(text))
        allowed = set(weekly.LINK_RE.findall(T1 + T2)) - {
            "https://www.reddit.com/r/SaaS/comments/drop1/x/", "https://www.reddit.com/r/SaaS/comments/drop2/y/"}
        self.assertTrue(links)
        self.assertTrue({l.rstrip('/') for l in links} <= {l.rstrip('/') for l in allowed})
        self.assertNotIn("drop1", text)
        # missed-call posts from two days cluster into the top problem
        self.assertEqual(len(ranked[0]["posts"]), 2)
        self.assertIn("Skipped (hunt file but no triage file): 2026-11-27.", text)
        self.assertIn("Nothing was posted", text)
        self.assertTrue(text.rstrip().endswith("DONE"))

    def test_cli_writes_file(self):
        self.assertEqual(weekly.main(["--out-dir", self.d, "--week-ending", "2026-11-29"]), 0)
        self.assertTrue(os.path.exists(os.path.join(self.d, "weekly-2026-11-29.md")))

    def test_window_excludes_old_days(self):
        text, ranked = weekly.build(self.d, dt.date(2026, 11, 30))  # window 11-24..11-30
        self.assertNotIn("t1a", text)

    def test_fallback_to_hunt_csv_when_no_triage(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        with open(os.path.join(d, "2026-11-29.csv"), "w") as f:
            f.write("rank,id,sub,created_utc,prescore,pain_hits,money_hits,author,title,permalink\n")
            f.write("1,p1,HVAC,1,12,x,y,ann,Owner would pay for missed-call coverage,https://www.reddit.com/r/HVAC/comments/p1/a/\n")
            f.write("2,p2,Etsy,1,9,x,y,bob,Etsy seller drowning in listing rewrites,https://www.reddit.com/r/EtsySellers/comments/p2/b/\n")
            f.write("3,p3,bookkeeping,1,6,x,y,cam,Spreadsheet cleanup every month,https://www.reddit.com/r/bookkeeping/comments/p3/c/\n")
        text, ranked = weekly.build(d, dt.date(2026, 11, 29))
        self.assertEqual(len(ranked), 3)
        self.assertIn("code-scored", text)
        self.assertIn("/r/HVAC/comments/p1/a", text)
        self.assertIn("/r/EtsySellers/comments/p2/b", text)
        self.assertIn("/r/bookkeeping/comments/p3/c", text)
        self.assertIn("Nothing was posted", text)


if __name__ == "__main__":
    unittest.main()
