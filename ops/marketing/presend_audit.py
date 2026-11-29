#!/usr/bin/env python3
"""Pre-send audit (HM-48). Run from ops/marketing: python3 presend_audit.py
Checks every Plan A row in send-master.md: draft found, address found, not on
do-not-email.md, no duplicate (type, address), a first email not already logged
sent, no bounce or reject in sent-log, and lists follow-ups whose first email
isn't logged sent yet (send those only once it is). Read-only. Sends nothing."""
import re, collections
sm = open('send-master.md').read()
a = sm[sm.index('## Plan A'):sm.index('## Plan B') if '## Plan B' in sm else None]
dne = open('do-not-email.md').read().lower()
sent = open('sent-log.md').read().lower().split('\n')
emre = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')
day, res, cnt = None, [], collections.Counter()
for l in a.split('\n'):
    m = re.match(r'### (\w+ \d{4}-\d\d-\d\d)', l)
    if m:
        day = m.group(1); continue
    m = re.match(r'\| ([^|]+?) \| ([^|]+?) \| `([^ `]+)[^`]*`(?: #(\d+))? \|', l)
    if not m or m.group(1) == 'Type':
        continue
    typ, biz, f, n = m.groups()
    t = open(f).read()
    h = re.search(r'^#{2,4} %s\. .*$' % n, t, re.M) if n else None
    if not h:
        key = re.escape(biz.split('(')[0].strip()[:20])
        h = re.search(r'^#{2,4} .*%s.*$' % key, t, re.M | re.I)
    seg = t[h.start():h.start() + 1500] if h else ''
    e = emre.findall(seg); em = e[0].lower() if e else None
    fl = []
    if not h: fl.append('NO-DRAFT')
    if not em: fl.append('NO-EMAIL')
    else:
        cnt[(typ, em)] += 1
        if em in dne: fl.append('DO-NOT-EMAIL')
        ls = [x for x in sent if em in x]
        sl = [x for x in ls if re.search(r'\bsent\b', x) and 'drafted' not in x]
        if typ.startswith('First') and sl: fl.append('FIRST-ALREADY-SENT')
        if typ.startswith('Follow') and not sl: fl.append('WAIT:first-not-logged-sent')
        if any(re.search(r'bounc|reject|not found|do-not-email|5\.7', x) for x in ls): fl.append('BOUNCE/REJECT')
    res.append((day, typ, biz, f, n, em, fl))
dups = [k for k, v in cnt.items() if v > 1]
bad = [r for r in res if [x for x in r[6] if not x.startswith('WAIT')]]
print(f"{len(res)} rows; duplicates: {dups or 'none'}; blocking flags: {len(bad)}")
for r in bad: print('BLOCK', r)
w = [r for r in res if 'WAIT:first-not-logged-sent' in r[6]]
print(f"{len(w)} follow-ups wait on their first email being logged sent")
