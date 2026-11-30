"""Three-way match (PO vs receipts vs invoices) recomputed from the raw source sheets in Synthetic_Inputs.xlsx.

Receipts and invoices are aggregated by PO line BEFORE joining, so split deliveries and split invoices do not multiply rows.
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
matplotlib.rcParams["svg.hashsalt"] = "fixed"
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
SRC = ROOT / "Synthetic_Inputs.xlsx"
IMG = ROOT / "images"
IMG.mkdir(exist_ok=True)
BLUE, ORANGE, GREY = "#1f4e79", "#e08a1e", "#9aa5b1"


def clean(ax, title, ylabel=""):
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(IMG / name, format="svg")
    plt.close(fig)

po = pd.read_excel(SRC, sheet_name="PurchaseOrders")
rc = pd.read_excel(SRC, sheet_name="Receipts")
iv = pd.read_excel(SRC, sheet_name="Invoices")
iv["Amount"] = iv.Invoice_Qty * iv.Invoice_UnitPrice_EGP

orph_r = rc[~rc.PO_Line.isin(po.PO_Line)]
orph_i = iv[~iv.PO_Line.isin(po.PO_Line)]
print("Orphan receipts:", orph_r.Receipt_ID.tolist(), "| orphan invoices:", orph_i.Invoice_ID.tolist(), "| orphan invoice amount:", orph_i.Amount.sum())

r = rc[rc.PO_Line.isin(po.PO_Line)].groupby("PO_Line").Receipt_Qty.sum().rename("Received_Qty")
i = iv[iv.PO_Line.isin(po.PO_Line)].groupby("PO_Line").agg(Invoiced_Qty=("Invoice_Qty", "sum"), Invoice_Amount=("Amount", "sum"))
m = po.set_index("PO_Line").join(r).join(i).fillna(0)
m["Overbilled_Qty"] = (m.Invoiced_Qty - m.Received_Qty).clip(lower=0)
ivp = iv.merge(po[["PO_Line", "PO_UnitPrice_EGP"]], on="PO_Line")  # orphan invoice drops out here
ivp["PV"] = ivp.Invoice_Qty * (ivp.Invoice_UnitPrice_EGP - ivp.PO_UnitPrice_EGP)
m["Price_Variance"] = ivp.groupby("PO_Line").PV.sum().reindex(m.index).fillna(0)
m["Exception"] = ((m.Overbilled_Qty > 0) | (m.Price_Variance != 0)).astype(int)
m["Short_Received"] = ((m.Received_Qty < m.Ordered_Qty)).astype(int)

# Checks against the reference figures in the README and the FactMatch sheet
fm = pd.read_excel(SRC, sheet_name="FactMatch").set_index("PO_Line")
assert (m.Received_Qty == fm.Received_Qty).all() and (m.Invoiced_Qty == fm.Invoiced_Qty).all()
assert (m.Invoice_Amount == fm.Invoice_Amount_EGP).all()
assert m.Invoice_Amount.sum() == 46970 and m.Exception.sum() == 3
assert m.Overbilled_Qty.sum() == 20 and m.Price_Variance.sum() == 640 and orph_i.Amount.sum() == 1485

print("\n", m.drop(columns="Short_Received").to_string())
m.to_csv(ROOT / "match_by_po_line.csv")
print("\nExceptions:\n", m[m.Exception == 1][["Supplier", "Overbilled_Qty", "Price_Variance"]].to_string())
print("\nLines not fully received (ordered > received):", m[m.Short_Received == 1].index.tolist())
s = m.groupby("Supplier").agg(Lines=("Ordered_Qty", "count"), Exceptions=("Exception", "sum"), Invoice_Amount=("Invoice_Amount", "sum"),
                              Overbilled_Qty=("Overbilled_Qty", "sum"), Price_Variance=("Price_Variance", "sum"))
print("\n", s.to_string()); s.to_csv(ROOT / "summary_by_supplier.csv")

fig, ax = plt.subplots(1, 3, figsize=(12, 3.8))
ax[0].bar(s.index, s.Exceptions, color=BLUE)
for k, v in enumerate(s.Exceptions): ax[0].text(k, v, int(v), ha="center", va="bottom")
ax[0].set_yticks(range(0, int(s.Exceptions.max()) + 2)); clean(ax[0], "Exception lines by supplier (of 4 each)")
e = m[m.Exception == 1]
ax[1].bar(e.index, e.Overbilled_Qty, color=ORANGE); clean(ax[1], "Overbilled quantity by exception line")
ax[2].bar(e.index, e.Price_Variance, color=BLUE); clean(ax[2], "Price variance by exception line (EGP)")
for a_, col in zip(ax[1:], ["Overbilled_Qty", "Price_Variance"]):
    for k, v in enumerate(e[col]): a_.text(k, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
save(fig, "exceptions.svg")
print("\nAll checks passed.")
