#!/usr/bin/env python3
"""Reply-1 fact check (HM-50). Run from ops/marketing: python3 reply1_check.py
Each per-lead Reply 1 that quotes a Gemini list ("named on <date> for "<question>"")
must match data/ai-answers.json exactly: same question, Nov 13, 2026, and the same
names in the same order. Read-only."""
import re, json
d = json.load(open('../../data/ai-answers.json'))
it = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
A = {x['question'].lower(): x['named'] for x in it}
tot, bad = 0, []
for f in ['replies-variant-a-1.md', 'replies-variant-a-2.md', 'replies-leads-8.md']:
    t = open(f).read()
    for m in re.finditer(r'^### (\d+)\. (.*)$', t, re.M):
        e = t.find('\n### ', m.end()); seg = t[m.end():e if e > 0 else None]
        q = re.search(r'named(?: with (.+?))? on (\w+ \d+, \d{4}) for "([^"]+)"', seg)
        if not q: continue
        tot += 1
        names = [n.strip() for n in re.findall(r'^(?:\d+\.|-) (.+)$', seg.split('```')[1] if '```' in seg else seg, re.M)]
        exp = A.get(q.group(3).lower())
        if exp is None: bad.append((f, m.group(2)[:40], 'question not in data')); continue
        if q.group(1): exp = [n for n in exp if n != q.group(1)]
        if q.group(2) != 'Nov 13, 2026': bad.append((f, m.group(2)[:40], 'date ' + q.group(2)))
        elif names != exp: bad.append((f, m.group(2)[:40], names, exp))
print(f"{tot} Reply-1 Gemini lists checked; {len(bad)} mismatches")
for b in bad: print('MISMATCH', b)
