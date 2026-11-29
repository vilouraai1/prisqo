#!/usr/bin/env python3
"""Copy lint (HM-56). Run from ops/marketing: python3 copy_lint.py
Every Plan A draft in send-master.md: greeting to question 25-45 words, exactly one "?",
no link, no price, opt-out line, footer. Read-only."""
import re
sm=open('send-master.md').read(); a=sm[sm.index('## Plan A'):sm.index('## Plan B') if '## Plan B' in sm else None]
out=[];n=0
for l in a.split('\n'):
    m=re.match(r'\| (First email|Follow-up) \| ([^|]+?) \| `([^ `]+)[^`]*`(?: #(\d+))? \|',l)
    if not m: continue
    typ,biz,f,num=m.groups(); t=open(f).read()
    h=re.search(r'^#{2,4} %s\. .*$'%num,t,re.M) if num else re.search(r'^#{2,4} .*%s.*$'%re.escape(biz.split('(')[0].strip()[:20]),t,re.M|re.I)
    e=t.find('\n### ',h.end()); seg=t[h.end():e if e>0 else None]
    blocks=re.findall(r'```\w*\n(.*?)```',seg,re.S)
    if not blocks: out.append((biz,'NO CODE BLOCK'));continue
    b=blocks[0]; n+=1
    body=b.split('\n\n',1)[1] if b.startswith('To:') else b
    lines=[x for x in body.split('\n')]
    # greeting to question
    txt='\n'.join(lines)
    gi=re.search(r'^(Hi|Hello|Hey)[^\n]*',txt,re.M)
    qi=[mm.end() for mm in re.finditer(r'\?',txt)]
    fl=[]
    if not gi: fl.append('no greeting')
    if len(qi)!=1: fl.append(f'{len(qi)} question marks')
    if gi and qi:
        w=len(txt[gi.start():qi[-1]].split())
        if not 25<=w<=45: fl.append(f'{w} words')
    if re.search(r'https?://|www\.|\.com/',body): fl.append('link')
    if re.search(r'\$\d',body): fl.append('price')
    if not re.search(r'reply "no"',body,re.I): fl.append('no opt-out')
    if '357 E Corporate Dr, Lewisville, TX' not in body: fl.append('no footer')
    if fl: out.append((typ,biz,f,num,fl))
print(n,'drafts linted;',len(out),'flagged')
for o in out: print(o)
