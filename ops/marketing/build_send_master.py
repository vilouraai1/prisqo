import re,datetime as dt,collections,csv
import os
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'')
S=collections.OrderedDict()
def add(day,typ,biz,src):
    d=dt.date.fromisoformat(day); S.setdefault(d,[]).append((typ,biz,src))
def tables(f,label):
    day=None
    for l in open(P+f):
        m=re.match(r'### \w{3} (20\d\d-\d\d-\d\d)',l)
        if m: day=m.group(1); continue
        if l.startswith('## '): day=None
        if day and l.startswith('|') and not l.startswith('|---') and not re.match(r'\|\s*(Type|Business)\s*\|',l):
            c=[x.strip() for x in l.strip().strip('|').split('|')]
            if f=='send-calendar-hm-26.md': add(day,c[0],c[1],c[3])
            else: add(day,'First email',c[0],c[3])
def bullets(f,label):
    for l in open(P+f):
        m=re.match(r'- \*\*\w{3} (20\d\d-\d\d-\d\d)\*\*: (.*) \(\d+\)\s*$',l)
        if m:
            for n in re.split(r', (?=#?\d+\.? )',m.group(2)):
                add(m.group(1),'Follow-up',re.sub(r'^#?\d+\.? ','',n),f)
tables('send-calendar-hm-26.md','HM-26'); bullets('followups-11.md','HM-27'); tables('replies-leads-8.md','HM-33'); bullets('followups-13.md','HM-34'); tables('replies-agencies-2.md','HM-40'); bullets('followups-agencies-2.md','HM-40')
S=collections.OrderedDict(sorted(S.items()))
over=[(d,len(v)) for d,v in S.items() if len(v)>5]
HOL={dt.date(2026,12,24),dt.date(2026,12,25),dt.date(2026,12,31),dt.date(2027,1,1)}
def bd(d):
    return d.weekday()<5 and d not in HOL
def shift(d,n):
    while n:
        d+=dt.timedelta(1)
        if bd(d): n-=1
    return d
R0=dt.date(2026,12,7)
# Plan B: result contacts take 12-07 and the next 4 business days; everything from 12-04 shifts 5 business days
B=collections.OrderedDict()
for d,v in S.items():
    nd=shift(d,5) if d>=R0 else d
    B.setdefault(nd,[]).extend(v)
mc=list(csv.DictReader(open(P+'missed-call/missed-call-test.csv')))
ch=collections.Counter(r['result_channel'] for r in mc)
rd=[R0]+[shift(R0,i) for i in range(1,5)]
res=[(r['id'] if 'id' in r else r[list(r)[0]],r.get('business') or r.get('practice') or r[list(r)[1]],r['result_channel']) for r in mc]
order=[x for x in res if x[2]=='email']+[x for x in res if x[2]=='form']+[x for x in res if x[2]=='callback']
RES=collections.defaultdict(list)
for i,x in enumerate(order[:25]): RES[rd[i//5]].append(('Result ('+x[2]+')',f"{x[0]} {x[1]}",'missed-call/'+('followup-template.md' if x[2]=='email' else 'result-by-form-or-phone.md')))
for d,v in RES.items(): B[d]=v+B.get(d,[])
B=collections.OrderedDict(sorted(B.items()))
overB=[(d,len(v)) for d,v in B.items() if len(v)>5]
fmt=lambda d:d.strftime('%a %Y-%m-%d')
def cal(M):
    o=[]
    for d,v in M.items():
        o.append(f"### {fmt(d)} ({len(v)})\n\n| Type | Business | Draft |\n|---|---|---|")
        for t,b,s in v: o.append(f"| {t} | {b} | {s if s.startswith(chr(96)) else chr(96)+s+chr(96)} |")
        o.append("")
    return "\n".join(o)
tot=sum(len(v) for v in S.values())
lastA=max(S); lastB=max(B)
doc=f"""# Master send calendar, 2026-11-30 to {lastB} (HM-35; agencies added by HM-40)

**Plan only. Nothing has been sent. Jilsha sends every email, form and callback herself.** Built {dt.date.today().isoformat()} (America/Chicago) by script from the six files that each schedule sends: `send-calendar-hm-26.md`, `followups-11.md`, `replies-leads-8.md`, `followups-13.md`, `replies-agencies-2.md` and `followups-agencies-2.md`. If one of those changes, rebuild this: `python3 ops/marketing/build_send_master.py`.

## Why this exists
The 5-a-day cap is across everything Jilsha sends, but the sends live in six files. Together they fill every weekday from Mon 2026-11-30 to {fmt(max(S))} at or near the cap (see the day counts below). That leaves **no room for the $49 missed-call result contacts** (`missed-call/README.md`: Hark drafts them Fri 2026-12-04 from the call log, callbacks are logged through Fri noon, and they count toward the same cap). Those results go to practices that just got 3 logged test calls. They're the warmest contacts on the board and the only ones tied to a paid offer, so they shouldn't wait behind cold first emails until January.

## Which plan applies
- **Plan A (default):** Jilsha has *not* given the $49 go (PR #47) and set up payment by Thu 2026-12-03. The calendars stand as written. {tot} sends, {fmt(min(S))} to {fmt(lastA)}. No day is over 5{'' if not over else ' (CHECK: '+str(over)+')'}.
- **Plan B:** the $49 go and payment are in place by Thu 2026-12-03. Result contacts take every slot on {', '.join(fmt(d) for d in rd)} ({ch['email']} emails, then {ch['form']} forms, then {ch['callback']} callbacks: {len(order)} contacts, at most 5 a day). Fri 2026-12-04 keeps its 5 planned sends, since the call log isn't closed until Fri noon. Everything planned from Mon 2026-12-07 on moves **5 business days later, same order, same daily counts**. Holidays skipped: 12-24, 12-25, 12-31, 2027-01-01. Follow-ups keep at least 4 business days after their first emails because everything moves together. Last send: {fmt(lastB)}. No day is over 5{'' if not overB else ' (CHECK: '+str(overB)+')'}.
- A result contact goes only when its practice has all 3 calls logged. Any slot a practice can't use goes to the next one in the list, or stays empty. Cold sends aren't pulled forward into it.
- The success read (pain-check: ≥4 replies and ≥1 paid within 7 days of result emails) is due **{fmt(shift(rd[-1],5))}** under Plan B.

## Checks the script ran
- Per-day totals across all six files: max {max(len(v) for v in S.values())} (Plan A), max {max(len(v) for v in B.values())} (Plan B).
- Weekends and holidays: none scheduled.
- Gates are unchanged: bounce check before 12-01, daily inbox/spam check, a sent-log line per send, `do-not-email.md`, skip on reply or "no".

## Plan A: as the files have it

{cal(S)}
## Plan B: $49 go by Thu 2026-12-03

{cal(B)}
## Summary

- One view of every planned send. Plan A: {tot} sends to {fmt(lastA)}. Plan B adds {len(order)} result contacts on 12-07 to {rd[-1].strftime('%m-%d')} and moves the rest 5 business days, to {fmt(lastB)}.
- No day over 5 in either plan, no weekend or holiday sends.
- Jilsha decides which plan by Thu 2026-12-03 (the $49 go plus a payment link or invoice).

DONE
"""
assert not over and not overB, (over,overB)
assert all(bd(d) for d in B) and all(d.weekday()<5 for d in S)
open(P+'send-master.md','w').write(doc)
print(tot,len(order),fmt(lastA),fmt(lastB),max(len(v) for v in S.values()),max(len(v) for v in B.values()),ch, [ (fmt(d),len(v)) for d,v in S.items()])
