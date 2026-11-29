# Etsy 1099-K catch-up: intake and 72-hour delivery (HM-45)

This is for when someone on the r/Bookkeeping thread, or anywhere else, says yes to the template or the done-for-you catch-up in `offer.md`. **Jilsha does all messaging and billing herself. Hark sends nothing.** Jilsha sets the fee (`[FEE]`). Payment goes by a Stripe Payment Link or invoice she creates.

## 1. Reply to a "yes" (Jilsha posts or DMs; no link, no price until asked)
```
Glad it helps. To set it up for your client's year I'd need:
1. Which tax year, and how many Etsy shops are under that TIN?
2. Did Etsy collect the sales tax, or did the seller collect it with Etsy's tax tool?
3. Do you want the template to run yourself, or should I do the catch-up and send it back reconciled?
```
If they ask the price, give Jilsha's `[FEE]` for the option they picked, in one line.

## 2. Intake checklist (done-for-you)
- [ ] 12 Monthly Statement CSVs for the tax year: Shop Manager > Finances > Monthly statements > Generate CSV, one per month, per shop.
- [ ] The 1099-K PDF, or the numbers in Box 1a and Boxes 5a to 5l.
- [ ] Optional: the Etsy Payments Sales CSV for the full year (Download Data, month left blank). Etsy says its Gross column ties to Box 1a.
- [ ] The answer to the sales tax question (sets B5).
- [ ] Never ask for the Etsy login or bank details. Files only, sent by email or shared drive.
- [ ] Agree that the client's files are deleted after delivery.

## 3. Delivery steps (target: within 72 hours of receiving the files)
1. Copy `etsy-1099k-reconciliation.xlsx`. Clear the example rows (Import A2:I) and the yellow inputs.
2. Paste each month's rows into Import, in month order, without repeating headers. Check the row count against the CSVs.
3. Enter Box 1a, set B5, and enter Box 5a to 5l on Monthly column E.
4. If the variance is 0.00, go to step 6.
5. If the variance isn't 0.00, work through the README checklist in order: timing (look at the year total versus the months), the B5 setting, missing or duplicate months, a second shop, then the "Other" rows. If it still doesn't tie, sum the Etsy Payments Sales CSV Gross column and compare it order by order.
6. Write a short cover note:
   - whether it ties;
   - each variance with its cause and the rows behind it;
   - the Schedule C totals (refunds, listing fees, other Etsy fees, processing fees, ads, shipping labels, credits);
   - one line saying it's a reconciliation, not tax advice, and the preparer decides the return.
7. Send the workbook and the note. Jilsha sends them. Bill on delivery or before, as she chooses.
8. Delete the client's files from working folders after they confirm receipt.

## 4. Template-only sale
Send the clean template (example data left in, so they can see it tie), the README, and the intake list in section 2 so they can run it themselves.

## 5. Log it
In `ops/reddit-hunt/tracker.csv`, record the thread, `posted_by_jilsha`, `replies`, `yeses` and `revenue`, only as Jilsha reports them. A third sale makes this a template candidate (SPEC.md §0).

## Summary
- A "yes" reply with three scoping questions, an intake checklist with no logins, an 8-step 72-hour delivery, a template-only path, and tracker logging.
- Nothing sent.

DONE
