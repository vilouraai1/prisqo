import io, json, os, sqlite3, sys, tempfile, unittest, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import hunt  # noqa: E402

NOW = "2026-11-29T12:00:00Z"
FIX = os.path.join(HERE, "fixtures", "listing.json")


def read(p):
    with open(p) as f:
        return f.read()


def body():
    with open(FIX, "rb") as f:
        return f.read()


class Resp(io.BytesIO):
    pass


def http_error(code, headers=None):
    return urllib.error.HTTPError("u", code, "x", headers or {}, None)


class FakeOpener:
    """Returns queued results in order; records requests."""
    def __init__(self, results):
        self.results = list(results)
        self.reqs = []

    def __call__(self, req, timeout=None):
        self.reqs.append(req)
        r = self.results.pop(0) if self.results else 200
        if r == 200:
            return Resp(body())
        if isinstance(r, tuple):
            raise http_error(*r)
        raise http_error(r)


class Clock:
    def __init__(self):
        self.t = 1000.0
        self.slept = []

    def mono(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


def client(results, clock=None, gap=2.0):
    clock = clock or Clock()
    op = FakeOpener(results)
    return hunt.RedditClient(min_gap=gap, opener=op, sleep=clock.sleep, monotonic=clock.mono), op, clock


def fixture_posts():
    posts, _ = hunt.parse_listing(body())
    return [("smallbusiness", p) for p in posts]


class TestParseAndScore(unittest.TestCase):
    def setUp(self):
        self.now = hunt.parse_now(NOW)
        self.phr = hunt.load_phrases()

    def test_filter_window_sticky_nsfw_deleted(self):
        ts = self.now.timestamp()
        kept = [p["id"] for _, p in fixture_posts() if hunt.keep_post(p, ts, 24)]
        self.assertEqual(kept, ["aaa1", "aaa2", "aaa6", "aaa7", "aaa8"])

    def test_known_post_in_db_not_candidate(self):
        con = hunt.open_db(":memory:")
        con.execute("INSERT INTO posts (id,sub,title,created_utc,permalink,prescore,first_seen,last_seen)"
                    " VALUES ('aaa6','smallbusiness','old',0,'x',0,'2026-11-28','2026-11-28')")
        n, rows = hunt.process(con, fixture_posts(), self.now, 24, self.phr)
        self.assertEqual(n, 3)  # aaa1, aaa2, aaa8 (aaa7 has no pain phrase)
        self.assertNotIn("aaa6", [r["id"] for r in rows])
        self.assertEqual(con.execute("SELECT last_seen FROM posts WHERE id='aaa6'").fetchone()[0], "2026-11-29")

    def test_case_and_curly_apostrophe(self):
        self.assertEqual(hunt.match_pain("IS THERE A TOOL", self.phr), ["is there a tool"])
        self.assertIn("i'd pay for", hunt.match_pain("I\u2019d pay for that", self.phr))
        self.assertIn("can't keep up", hunt.match_pain("We CAN\u2019T KEEP UP", self.phr))

    def test_exact_prescores(self):
        posts = {p["id"]: p for _, p in fixture_posts()}
        def s(i):
            p = posts[i]
            return hunt.prescore(p["title"], p["selftext"], p.get("link_flair_text"), self.phr)[0]
        # aaa1: 2 pain (is there a tool, spreadsheet)=4 + money 'clients'=1 + owner 'i run a'=2
        self.assertEqual(s("aaa1"), 7)
        # aaa2: 1 pain (frustrated with)=2, no money, no owner
        self.assertEqual(s("aaa2"), 2)
        # aaa8: 1 pain (i'd pay for)=2 + dollar amount=3
        self.assertEqual(s("aaa8"), 5)
        self.assertGreater(s("aaa1"), s("aaa2"))

    def test_money_whole_words_and_cap(self):
        self.assertEqual(hunt.match_money("adsense"), [])
        txt = "clients customers revenue payroll profit staff overhead"
        self.assertEqual(hunt.prescore("spreadsheet", txt, "", self.phr)[0], 2 + 5)

    def test_top_k(self):
        self.assertEqual(hunt.top_k(10), 2)
        self.assertEqual(hunt.top_k(1), 1)
        self.assertEqual(hunt.top_k(0), 0)
        self.assertEqual(hunt.top_k(200), 25)
        self.assertEqual(hunt.top_k(125), 25)


class TestRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.subs = os.path.join(d, "subs.txt")
        with open(self.subs, "w") as f:
            f.write("# test\nsmallbusiness\n\nr/SmallBusiness\n")
        self.args = hunt.build_args(["--subs-file", self.subs, "--db", os.path.join(d, "h.db"),
                                     "--out-dir", os.path.join(d, "out"), "--date", NOW])

    def tearDown(self):
        self.tmp.cleanup()

    def test_dedupe_across_runs_and_outputs(self):
        c, op, _ = client([200])
        self.assertEqual(hunt.run(self.args, c), 0)
        self.assertEqual(len(op.reqs), 1)  # duplicate sub ignored, after=None so one page
        out = os.path.join(self.args.out_dir, "2026-11-29.csv")
        with open(out) as f:
            lines = f.read().splitlines()
        self.assertEqual(lines[0], ",".join(hunt.CSV_COLS))
        self.assertEqual(len(lines), 2)  # 4 candidates -> k=1
        self.assertIn("aaa1", lines[1])
        md = read(os.path.join(self.args.out_dir, "2026-11-29.md"))
        self.assertIn("Candidates (new, phrase-matched): 4.", md)
        self.assertIn("Nothing was posted.", md)
        c2, _, _ = client([200])
        self.assertEqual(hunt.run(self.args, c2), 0)
        with open(out) as f:
            self.assertEqual(len(f.read().splitlines()), 1)  # nothing re-emitted
        md = read(os.path.join(self.args.out_dir, "2026-11-29.md"))
        self.assertIn("No candidates today.", md)
        con = sqlite3.connect(self.args.db)
        self.addCleanup(con.close)
        self.assertEqual(con.execute("SELECT in_daily FROM posts WHERE id='aaa1'").fetchone()[0], "2026-11-29")
        self.assertIsNone(con.execute("SELECT in_daily FROM posts WHERE id='aaa2'").fetchone()[0])

    def test_404_skips_and_others_scan(self):
        with open(self.subs, "w") as f:
            f.write("gone_sub\nsmallbusiness\n")
        c, op, _ = client([404, 200])
        self.assertEqual(hunt.run(self.args, c), 0)
        md = read(os.path.join(self.args.out_dir, "2026-11-29.md"))
        self.assertIn("1 ok, 1 skipped (gone_sub (HTTP 404))", md)
        self.assertIn("aaa1", read(os.path.join(self.args.out_dir, "2026-11-29.csv")))

    def test_missing_subs_file_is_error(self):
        self.args.subs_file = os.path.join(self.tmp.name, "nope.txt")
        self.assertNotEqual(hunt.run(self.args), 0)

    def test_dry_run_no_http(self):
        self.args.dry_run = True
        c, op, _ = client([])
        self.assertEqual(hunt.run(self.args, c), 0)
        self.assertEqual(op.reqs, [])
        self.assertFalse(os.path.exists(self.args.out_dir))


class TestHttp(unittest.TestCase):
    def test_429_then_200_retries_and_sleeps(self):
        c, op, clock = client([(429, {"Retry-After": "7"}), 200])
        status, b = c.get("https://www.reddit.com/r/x/new.json")
        self.assertEqual(status, 200)
        self.assertIn(7.0, clock.slept)
        self.assertEqual(len(op.reqs), 2)

    def test_repeated_429_skips_sub(self):
        c, op, clock = client([429, 429, 429])
        posts, err = hunt.fetch_sub(c, "x", 0, 24)
        self.assertEqual(posts, [])
        self.assertEqual(err, "HTTP 429")
        self.assertEqual(len(op.reqs), 3)
        self.assertIn(30, clock.slept)
        self.assertIn(60, clock.slept)

    def test_5xx_retry_once(self):
        c, op, clock = client([503, 503])
        self.assertEqual(c.get("https://www.reddit.com/r/u/new.json")[0], 503)
        self.assertEqual(len(op.reqs), 2)
        self.assertIn(10, clock.slept)

    def test_user_agent_on_every_request(self):
        c, op, _ = client([429, 200, 404])
        c.get("https://www.reddit.com/r/a/new.json")
        c.get("https://www.reddit.com/r/b/new.json")
        self.assertEqual(len(op.reqs), 3)
        for r in op.reqs:
            self.assertEqual(r.get_header("User-agent"), hunt.DEFAULT_UA)
            self.assertEqual(r.get_header("Accept"), "application/json")

    def test_gap_between_requests(self):
        c, op, clock = client([200, 200], gap=2.0)
        stamps = []
        orig = op.__call__
        def rec(req, timeout=None):
            stamps.append(clock.t)
            return orig(req, timeout)
        c.opener = rec
        c.get("https://www.reddit.com/r/a/new.json")
        clock.t += 0.5  # work between requests
        c.get("https://www.reddit.com/r/b/new.json")
        self.assertGreaterEqual(stamps[1] - stamps[0], 2.0)

    def test_bad_json_skips(self):
        c = hunt.RedditClient(opener=lambda req, timeout=None: Resp(b"{not json"),
                              sleep=lambda s: None)
        self.assertEqual(hunt.fetch_sub(c, "x", 0, 24), ([], "bad JSON"))

    def test_second_page_only_when_window_not_reached(self):
        now = hunt.parse_now(NOW).timestamp()
        page = json.loads(body())
        page["data"]["after"] = "t3_next"
        for ch in page["data"]["children"]:
            ch["data"]["created_utc"] = now - 3600  # all recent -> may ask one more page
        raw = json.dumps(page).encode()
        calls = []
        def op(req, timeout=None):
            calls.append(req.full_url)
            return Resp(raw)
        c = hunt.RedditClient(opener=op, sleep=lambda s: None)
        posts, err = hunt.fetch_sub(c, "x", now, 24)
        self.assertIsNone(err)
        self.assertEqual(len(calls), 2)  # cap of 2 requests per sub
        self.assertIn("after=t3_next", calls[1])


class TestLookbackAndPayFocus(unittest.TestCase):
    def test_days_flag_sets_hours(self):
        args = hunt.build_args(["--days", "7"])
        self.assertEqual(args.hours, 168)

    def test_hours_wins_over_days(self):
        args = hunt.build_args(["--days", "7", "--hours", "24"])
        self.assertEqual(args.hours, 24)

    def test_env_hours_and_days(self):
        old = {k: os.environ.get(k) for k in ("REDDIT_HUNT_HOURS", "REDDIT_HUNT_DAYS")}
        try:
            os.environ.pop("REDDIT_HUNT_HOURS", None)
            os.environ["REDDIT_HUNT_DAYS"] = "7"
            self.assertEqual(hunt.build_args([]).hours, 168)
            os.environ["REDDIT_HUNT_HOURS"] = "48"
            self.assertEqual(hunt.build_args([]).hours, 48)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_pay_focus_bonus(self):
        now = hunt.parse_now(NOW)
        con = hunt.open_db(":memory:")
        n, rows = hunt.process(con, fixture_posts(), now, 24, hunt.load_phrases(), pay_focus=True)
        by = {r["id"]: r for r in rows}
        # aaa8 is not always emitted (top-k may pick only 1 of 4), so inspect the db
        score = con.execute("SELECT prescore FROM posts WHERE id='aaa8'").fetchone()[0]
        self.assertEqual(score, 5 + hunt.PAY_BONUS)
        score1 = con.execute("SELECT prescore FROM posts WHERE id='aaa1'").fetchone()[0]
        self.assertEqual(score1, 7)  # no pay-intent phrase, no bonus

    def test_max_pages_above_default(self):
        now = hunt.parse_now(NOW).timestamp()
        page = json.loads(body())
        page["data"]["after"] = "t3_next"
        for ch in page["data"]["children"]:
            ch["data"]["created_utc"] = now - 3600
        raw = json.dumps(page).encode()
        calls = []
        def op(req, timeout=None):
            calls.append(req.full_url)
            return Resp(raw)
        c = hunt.RedditClient(opener=op, sleep=lambda s: None)
        posts, err = hunt.fetch_sub(c, "x", now, 24, max_pages=3)
        self.assertIsNone(err)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
