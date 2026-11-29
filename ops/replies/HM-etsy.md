# HM-etsy: Etsy 1099-K reconciliation pack (from the Reddit hunt)

Date: 2026-11-29 (America/Chicago). Branch: hark-etsy-1099k. Requested by Jilsha in chat as the new top priority, picked from the Reddit hunt. Source post: r/Bookkeeping 1y56lqk (Hark can't open Reddit; built from the post summary she gave).

## What's in ops/reddit-hunt/etsy-1099k/
- `etsy-1099k-reconciliation.xlsx`: tabs Reconcile (Box 1a variance line and Schedule C totals), Monthly (Box 5 Jan to Dec variance) and Import (paste statement rows; formula columns J to O pre-filled for 2,000 rows). Formulas only, no macros.
- `import-template.csv` and two `example-statement-2025-0N.csv` files. All sample data is labeled EXAMPLE and made up.
- `README.md`: how to use it, the logic, and the causes of a variance.
- `reddit-reply.md`: 145 words, no link, no price, ends with "Happy to share the template I use if it'd help."
- `offer.md`: template for $29 to $49, or a done-for-you catch-up for $150 to $300 per shop-year, with the reasoning. Jilsha sets the fee.

## Sources (read 2026-11-29)
- Etsy Help, "How Is the Total on My 1099-K Calculated?" and "What Do I Need to Know About My 1099-K Tax Form?": gross sales aren't reduced by fees, refunds or shipping; sales tax Etsy collects and remits isn't reflected; the Etsy Payments Sales CSV Gross column ties to the form.
- Monthly statement column layout (Date, Type, Title, Info, Currency, Amount, Fees & Taxes, Net, Tax Details), as shown in seller guides.

## Caveats
- Update 2026-11-29 (HM-45): the workbook was recalculated with the Python `formulas` engine (not Excel itself). The example gives sale rows 162.00, Etsy-remitted tax 12.00, gross 150.00, variance 0.00 ("Ties to Box 1a") and net 83.51, as expected. Still worth one look in Google Sheets before sharing.
- Fee credits and odd rows are categorized by Title keywords. The "Other" total catches anything missed.
- Not tax advice.

## Summary
- Reusable Excel and Sheets template, example data, README, Reddit reply draft and offer, all under ops/reddit-hunt/etsy-1099k/.
- Docs and data only. Nothing sent or posted.

DONE
