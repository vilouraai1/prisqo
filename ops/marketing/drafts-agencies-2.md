# Agency partner drafts, round 2 (drafted 2026-11-29)

**Drafts only. Nothing has been sent.** Jilsha sends each one herself.

- Source: `ops/marketing/agency-leads-1.csv`. Each email address was found on the agency's own website on 2026-11-29. Each hook comes from that agency's own page.
- Skipped: every agency in `agency-emails.csv`, `sent-log.md` and `do-not-email.md`.
- Not used: Google Maps, LinkedIn and Reddit (Hark can't look these up).
- Format: cold-outreach rules. 25–45 words, no link, no price, one question, an opt-out line and the postal footer.
- Before sending: send at most 5 a day in total across every calendar, weekdays 8–10 AM Central, and add each send to `sent-log.md`.

## Address re-check (HM-54, 2026-11-29 ~12:06 PM CT)
- **All 13 addresses were found in the live HTML of the agency's own site**, at the `source_url` in `agency-leads-1.csv`. Each domain has an MX record (looked up via dns.google). None of the 13 is in `do-not-email.md` or `sent-log.md`.
- **Mail host, for the HM-22 rule.** If Decision 5 turns out to be Case 2, cold sends restart with Google-hosted leads only.
  - Google-hosted (6): Media Supreme, Green Tulip, Bigfoot, Clarion, Kheiri, Everyday Media.
  - The other 7 wait in that case.

| Domain | Mail host |
|---|---|
| media-supreme.com | Google |
| lamplighterwebsolutions.com | self-hosted |
| greentulipdesign.com | Google |
| jleemarketing.org | Hostinger |
| bigfootbuildstudio.com | Google |
| clarionsol.com | Google |
| skylimitmedia.com | Microsoft 365 |
| quantivemarketing.com | self-hosted |
| pricklypeardigital.com | self-hosted (stableserver) |
| kheiriassociates.com | Google |
| everydaymediagroup.com | Google |
| stagetek.com | self-hosted |
| apexdigitech.com | Zoho |

Re-check the morning of each send (sites change). This doesn't prove the mailbox accepts mail; only a send shows that.

### 1. Media Supreme (Lewisville): hello@media-supreme.com

Hook: Home page leads with a 'Get Your Free Audit' offer for Lewisville and Flower Mound businesses. Words: 35.

```
To: hello@media-supreme.com
Subject: Quick question from Lewisville

Hi there,

Your site offers Lewisville businesses a free audit. I'm Jilsha, a few miles away in Lewisville; I built a report showing whether AI tools recommend a local business. Could it add something to your audits?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 2. Lamplighter Web Solutions (Flower Mound): hello@lamplighterwebsolutions.com

Hook: Offers review management (keeping listings correct and responding to reviews) alongside web design. Words: 39.

```
To: hello@lamplighterwebsolutions.com
Subject: AI answers for your clients

Hi there,

Your site lists review and listings work for Flower Mound businesses. I'm Jilsha in Lewisville; I built a report showing which businesses AI tools name, and the sources they lean on, often reviews. Would your clients find that useful?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 3. Green Tulip (Denton): oh-hey@greentulipdesign.com

Hook: Focuses on web design and SEO for small local service businesses in Denton. Words: 38.

```
To: oh-hey@greentulipdesign.com
Subject: Quick question from Lewisville

Hi there,

Green Tulip focuses on small service businesses in Denton. I'm Jilsha, nearby in Lewisville; I built a report showing whether AI tools recommend a local business. Would it help your clients, or would you rather I stopped here?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 4. JLee Marketing (Flower Mound): joseph@jleemarketing.org

Hook: Site asks 'Hey ChatGPT, who's the best roofer in Flower Mound?' and sells AI SEO to home service pros. Words: 37.

```
To: joseph@jleemarketing.org
Subject: AI answers for your clients

Hi Joseph,

I liked your "best roofer in Flower Mound" ChatGPT line. I'm Jilsha in Lewisville; I built a report that answers that question for any local business, with the names AI gives instead. Want to see a sample?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 5. Bigfoot Build Studio (Denton): justin@bigfootbuildstudio.com

Hook: Founder-led studio selling ChatGPT and AI search visibility (GEO) to Denton healthcare, clinic and contractor clients. Words: 37.

```
To: justin@bigfootbuildstudio.com
Subject: Quick question from Lewisville

Hi there,

You sell ChatGPT visibility to Denton clinics and contractors. I'm Jilsha in Lewisville; I built a quick report showing a business where AI names it, or who it names instead. Useful as a before-and-after for your clients?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 6. Clarion Solutions (McKinney): stanw@clarionsol.com

Hook: Veteran-owned McKinney agency that just added Answer Engine Optimization (marked NEW) to its services. Words: 38.

```
To: stanw@clarionsol.com
Subject: AI answers for your clients

Hi there,

I saw Answer Engine Optimization is new on Clarion's list. I'm Jilsha in Lewisville; I built a report showing whether AI tools recommend a local business and who they name instead. Would a sample help you pitch it?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 7. Sky Limit Media (Plano): office@skylimitmedia.com

Hook: Plano agency since 2000 that now lists AI Search Optimization next to local SEO and Google Business Profile work. Words: 37.

```
To: office@skylimitmedia.com
Subject: Quick question from Lewisville

Hi there,

Sky Limit now lists AI search optimization beside local SEO. I'm Jilsha in Lewisville; I built a report showing whether AI tools recommend a business and who they name instead. Could that help you start client conversations?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 8. Quantive Marketing (Frisco): info@quantivemarketing.com

Hook: Frisco Google Partner focused on auto repair, home services and healthcare clinics; offers a free audit. Words: 32.

```
To: info@quantivemarketing.com
Subject: AI answers for your clients

Hi there,

Your free audit targets auto shops, home services and clinics. I'm Jilsha in Lewisville; I built a report showing whether AI tools recommend a local business. Would it fit alongside your audit?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 9. Prickly Pear Digital (Dallas): info@pricklypeardigital.com

Hook: Founder Morgan builds websites and local SEO for Dallas small businesses, aimed at more calls. Words: 35.

```
To: info@pricklypeardigital.com
Subject: Quick question from Lewisville

Hi Morgan,

Your site promises Dallas small businesses more calls. I'm Jilsha in Lewisville; I test whether a business's phone gets answered and whether AI tools recommend it. Could that be useful to send your clients' way?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

**Alt (default unless Jilsha gives the $49 go; HM-53):** the version above pitches the missed-call test, which needs the $49 go (Decision 1). Without it, send this one instead. Words: 37.

```
To: info@pricklypeardigital.com
Subject: Quick question from Lewisville

Hi Morgan,

Your site promises Dallas small businesses more calls. I'm Jilsha in Lewisville; I built a report showing whether AI tools like Gemini recommend a local business. Could that be useful to send your clients' way?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```


### 10. Kheiri Associates (Frisco): info@kheiriassociates.com

Hook: Frisco agency that markets dental practices only (SEO, PPC, reputation) and blogs about DFW dental marketing. Words: 35.

```
To: info@kheiriassociates.com
Subject: AI answers for your clients

Hi there,

You market DFW dental practices only. I'm Jilsha in Lewisville; on Nov 13, 2026 I checked Gemini's answers for "best dentist" in several DFW cities. Would a report like that help with your dental clients?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 11. Everyday Media Group (Southlake): info@everydaymediagroup.com

Hook: Southlake agency (since 2016) whose Keller page says customers 'increasingly ask AI assistants for recommendations'. Words: 35.

```
To: info@everydaymediagroup.com
Subject: Quick question from Lewisville

Hi there,

Your Keller page says customers increasingly ask AI assistants for recommendations. I'm Jilsha in Lewisville; I built a report showing exactly what those assistants say about a business. Would it help in your client audits?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 12. Stagetek (Addison): info@stagetek.com

Hook: Addison agency with a Lewisville page promising SEO with 'monthly reporting in plain English'. Words: 38.

```
To: info@stagetek.com
Subject: AI answers for your clients

Hi there,

I liked your promise of SEO reporting in plain English. I'm Jilsha in Lewisville; I built a plain-English report showing whether AI tools recommend a local business, and who they name instead. Worth a look for your clients?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

### 13. Apex Digitech (Dallas): tj@apexdigitech.com

Hook: Dallas lead-gen agency for service businesses that 'measure success in revenue, not rankings'; serves dentists and medical practices. Words: 33.

```
To: tj@apexdigitech.com
Subject: Quick question from Lewisville

Hi there,

You measure success in revenue, not rankings. I'm Jilsha in Lewisville; I test whether local practices actually answer new-patient calls, and missed calls are where revenue leaks. Could that help your dental clients?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

**Alt (default unless Jilsha gives the $49 go; HM-53):** the version above pitches the missed-call test, which needs the $49 go (Decision 1). Without it, send this one instead. Words: 36.

```
To: tj@apexdigitech.com
Subject: Quick question from Lewisville

Hi there,

You measure success in revenue, not rankings. I'm Jilsha in Lewisville; I built a report showing whether AI tools recommend a local practice, and who they name instead. Could that help your dental clients?

If this isn't relevant, reply "no" and I won't email again.

Jilsha Jose, VilouraAI
VilouraAI, 357 E Corporate Dr, Lewisville, TX
```

