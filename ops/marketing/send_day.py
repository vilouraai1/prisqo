#!/usr/bin/env python3
"""Send-day sheet (HM-57). Run from ops/marketing: python3 send_day.py 2026-11-30
Writes send-day/<date>.md: the day's Plan A sends in order, each with its draft
copied exactly from the source file, plus the gates to tick first. Read-only on
drafts; sends nothing. Jilsha sends every email herself."""
import re, sys
date = sys.argv[1]
sm = open('send-master.md').read()
a = sm[sm.index('## Plan A'):sm.index('## Plan B') if '## Plan B' in sm else None]
sec = re.search(r'### (\w+) %s \((\d+)\)\n(.*?)(?=\n### |\n## |\Z)' % re.escape(date), a, re.S)
if not sec: sys.exit(f'No Plan A sends on {date}')
day, count, body = sec.groups()
items = []
for l in body.split('\n'):
    m = re.match(r'\| (First email|Follow-up) \| ([^|]+?) \| `([^ `]+)[^`]*`(?: #(\d+))? \|', l)
    if not m: continue
    typ, biz, f, n = m.groups(); t = open(f).read()
    h = re.search(r'^#{2,4} %s\. .*$' % n, t, re.M) if n else re.search(r'^#{2,4} .*%s.*$' % re.escape(biz.split('(')[0].strip()[:20]), t, re.M | re.I)
    e = t.find('\n### ', h.end()); seg = t[h.end():e if e > 0 else None]
    draft = re.findall(r'```\w*\n(.*?)```', seg, re.S)[0].rstrip()
    items.append((typ, h.group(0).lstrip('# ').strip(), f, n, draft))
out = [f'# Send day: {day} {date} ({len(items)} sends, Plan A)', '',
       '**Jilsha sends each one herself, 8–10 AM Central. Hark sends nothing.** Built by `send_day.py` from `send-master.md`; drafts copied exactly from their source files.', '',
       '## Before the first send (tick each)',
       '- [ ] `python3 presend_audit.py`, `python3 copy_lint.py` and `python3 reply1_check.py` all show 0 flags.',
       '- [ ] Checked vilouraai@gmail.com Inbox, Spam and All Mail. Skip anyone who replied, said "no", or bounced.',
       '- [ ] Follow-ups: each one\'s first email is in `sent-log.md` as sent, not bounced. Send it as a reply in that thread.',
       '- [ ] First emails: the cold-send gate (Decision 5, 11-24 bounce read) is cleared.',
       '- [ ] After each send: add a `sent-log.md` line with the date and time (CST).', '']
for i, (typ, head, f, n, d) in enumerate(items, 1):
    out += [f'## {i}. {typ}: {head}', f'Source: `{f}`' + (f' #{n}' if n else ''), '', '```', d, '```', '',
            'On a "yes": Reply 1 for this lead in `replies-variant-a-1.md`, `-a-2.md` or `replies-leads-8.md`.', '']
open(f'send-day/{date}.md', 'w').write('\n'.join(out))
print(f'send-day/{date}.md: {len(items)} sends')
