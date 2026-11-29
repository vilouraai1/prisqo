# Etsy 1099-K reconciliation template

This template ties a year of Etsy **Monthly Statement CSVs** to the **1099-K**: Box 1a (gross) and the Box 5 monthly amounts. It also totals refunds, listing fees, other Etsy fees, processing fees, ads, shipping labels and sales tax for Schedule C. It works in Excel and in Google Sheets (File > Import > Upload the .xlsx, or open it from Drive).

The yellow cells hold **EXAMPLE DATA**: two made-up months (Jan and Feb 2025, three fake orders). None of it is a real shop. With the example loaded, the Reconcile tab should show a variance of 0.00 and a net of 83.51 after Etsy costs. If it doesn't, the formulas didn't calculate in your app; tell us.

## Files
- `etsy-1099k-reconciliation.xlsx`: the template. Tabs:
  - `Reconcile`: the answer, with the variance line.
  - `Monthly`: Jan to Dec against 1099-K Box 5.
  - `Import`: paste statement rows here.
- `import-template.csv`: the 9 Etsy statement headers, for checking a download's column order.
- `example-statement-2025-01.csv`, `example-statement-2025-02.csv`: the example data as raw CSVs, in Etsy's column layout.

## How to use
1. In Etsy, go to Shop Manager > Finances > Monthly statements, then pick each month of the tax year and choose Generate CSV. That's 12 files.
2. On `Import`, clear the example rows (columns A to I only; the helper columns J to O are formulas). Paste each month's rows under the last one, without repeating the header. Columns must be: Date, Type, Title, Info, Currency, Amount, Fees & Taxes, Net, Tax Details. 2,000 rows are pre-filled with formulas; copy row 2001's J:O down if you need more.
3. On `Reconcile`:
   - Enter Box 1a.
   - Set B5 to Y if Etsy collected and remitted the sales tax (the usual case in marketplace-facilitator states), or N if the seller collected it with Etsy's sales tax tool and remitted it themselves.
4. On `Monthly`, enter the Box 5 amounts in column E. Column F shows each month's variance.

## The logic
- A `Sale` row ("Payment for Order") is the buyer's full payment: items, shipping and any sales tax Etsy added.
- Etsy takes marketplace sales tax back out on a separate `Tax` row ("Sales tax paid by buyer"). Etsy's help says sales tax it collects and remits is not in the 1099-K.
- So **Gross for 1099-K = Sale rows - Etsy-remitted sales tax**. Sales tax the seller collected through Etsy's tool stays in (B5 = N).
- Box 1a is **not** reduced by fees, refunds or shipping costs (Etsy help, "How Is the Total on My 1099-K Calculated?"). Those sit below the line on `Reconcile`, for Schedule C.
- Each row is categorized from its Type and Title:
  - Sale, Tax, Refund, Credit (Title contains "credit"), Listing fee, Other Etsy fee, Marketing, Shipping label, Deposit, and Other.
  - Deposits are ignored.
  - "Other" rows are summed so nothing disappears; review them.
- Money cells are read from text ("$1,234.56", "-$0.20", "--"). Costs use absolute values, so the sign Etsy shows doesn't matter.

## If the variance isn't 0
- **Timing:** statements are by posting date. A Box 5 month can differ around month ends while the year still ties. Check the year total first.
- **Wrong B5 setting:** some states, or older years, may have the seller collecting tax.
- **Missing or duplicate months:** check that the Monthly sale totals look right for each month.
- **Several shops:** one 1099-K covers every shop under the same taxpayer ID, so import all shops' statements.
- **Cancellations and other adjustments:** these may appear as rows the template puts under Other.
- **Etsy's own tie-out:** Etsy says the sum of the Gross column in the **Etsy Payments Sales** CSV (Download Data, whole year) equals Box 1a. Use it to find the orders behind a gap.

This is a working spreadsheet, not tax advice. The preparer decides what goes on the return.
