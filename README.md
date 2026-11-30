# Purchase three-way match: PO, receipt, invoice

> Synthetic case study. The data is fictional and was generated for this project. Analysis in Python (pandas); a Power BI draft is also included but not tested (see "Power BI status").

## Business question
Which PO lines need review because billed quantity exceeds what was received, or the invoice price differs from the PO?

## Key findings
- **12 PO lines, 3 exceptions (25%).** Matched invoice amount is EGP 46,970, overbilled quantity is 20 and invoice price variance is EGP 640.
- **SUP-B has two exceptions.** PO-005 was invoiced at 27 against a PO price of 25 (+EGP 300). PO-008 was invoiced at 30 against 28 (+EGP 340) and billed 170 against 160 received (10 over).
- **SUP-C has one:** PO-003 billed 140 against 130 received (10 over).
- **SUP-A has none.**
- **Not flagged but worth a look:** PO-004 received 120 of 140 ordered (invoiced 120, so it matches), and PO-012 has no receipts or invoices yet.
- **Orphans:** one receipt (GR-ORPHAN, 15 units) and one invoice (AP-ORPHAN, EGP 1,485, 15 units at 99) point to PO-999, which does not exist. They are excluded from the matched figures and listed separately.

![exceptions](images/exceptions.svg)

## Method
Receipts and invoices are split across two rows per PO line. `analysis.py` aggregates each by PO line first, then joins to the PO. Joining raw receipt and invoice rows would multiply rows. A line is an exception when invoiced quantity is above received quantity or the invoice price differs from the PO price.

## Validation
`analysis.py` rebuilds the match table from the three raw sheets and compares it with the `FactMatch` sheet on received qty, invoiced qty and invoice amount for all 12 lines. It also asserts the totals above. The checks pass.

## What I would check next
1. Ask SUP-B to explain the price change on PO-005 and PO-008.
2. Hold payment on the 10 overbilled units until the receipts are confirmed.
3. Trace PO-999 to find who raised it.

## Limits
Small synthetic sample. No fraud, approval, payment or policy conclusion is made. The 10-unit gaps could be timing, not error.

## Files
`Synthetic_Inputs.xlsx` (PO, receipts, invoices, match table), `analysis.py`, `Queries.pq`, `Measures.dax`, build guide, `.pbix` draft.

## Run it
```
pip install -r requirements.txt
python analysis.py
```
Reads `Synthetic_Inputs.xlsx`, runs the checks, prints the tables, and writes the CSV summaries and the charts in `images/`.

## Power BI status
A generated `.pbix` draft is included. It has not been opened or tested in Power BI Desktop, and the M and DAX in `Queries.pq` and `Measures.dax` have not been run there. Relationships, refresh, visuals and slicers still need native testing. Every number in this README comes from `analysis.py` (pandas), not from Power BI.

---
Synthetic data, prepared with assistant support. Not prior independent work and not a real company engagement. No employer or customer data is included.
