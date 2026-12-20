"""
Hermes tools are used only to read data.
They cannot change or delete any information from the file.

The data is stored in samples/samples.json.

The AI (LLM) decides:
- Which tool to use.
- Which time period to search.

Python performs the actual calculations, not the AI.

Calculation rules:

1. InvoiceType 1.1:
   This is a sales invoice.
   Its amount is added to the total.

2. InvoiceType 5.1:
   This is a credit note.
   Its amount is subtracted from the total.

3. CancellationMark != 0:
   This means the document has been cancelled.
   We completely ignore it.

4. Mark = None:
   This means the document has been issued,
   but has not been sent to AADE.
   We still include it in the calculations.
"""

import json
from datetime import date

# Repository root is two levels above experiments/week05/
DATA_PATH = "../../samples/samples.json"

# Load all documents once, when the module is imported
documents = json.load(open(DATA_PATH, encoding="utf-8"))

def is_cancelled(doc):
    """A non-zero CancellationMark means the document was cancelled."""
    return doc["CancellationMark"] != 0

def sign(doc):
    """How a document affects totals: +1 adds, -1 subtracts, 0 is ignored."""
    if is_cancelled(doc):
        return 0
    if doc["InvoiceType"] == "1.1":  # sales invoice
        return 1
    if doc["InvoiceType"] == "5.1":  # credit note
        return -1
    return 0  # unknown types are ignored, not guessed

def in_period(doc, date_from, date_to):
    """True if the issue date is inside [date_from, date_to]; None means no limit on that side."""
    issued = date.fromisoformat(doc["IssueDate"][:10])   # keep only YYYY-MM-DD
    if date_from is not None and issued < date_from:
        return False
    if date_to is not None and issued > date_to:
        return False
    return True

def documents_in(date_from, date_to):
    """All documents of the period, including cancelled ones."""
    return [d for d in documents if in_period(d, date_from, date_to)]

def count_documents(date_from=None, date_to=None):
    """Number of documents in the period, by type, cancelled and not transmitted."""
    docs = documents_in(date_from, date_to)
    by_type = {}
    for d in docs:
        key = d["InvoiceType"] + " " + d["DocumentType"]
        by_type[key] = by_type.get(key, 0) + 1
    return {
        "total": len(docs),
        "by_type": by_type,
        "cancelled": sum(1 for d in docs if is_cancelled(d)),
        "not_transmitted": sum(1 for d in docs if d["Mark"] is None),   # no Mark from AADE yet
    }

def get_totals(date_from=None, date_to=None):
    """Net value, VAT per rate, gross value, cost and gross profit for the period."""
    net = 0.0
    vat = 0.0
    cost = 0.0
    vat_by_rate = {}
    for d in documents_in(date_from, date_to):
        s = sign(d)
        if s == 0:
            continue
        for line in d["Details"]:
            net += line["NetTotal"] * s
            vat += line["VatTotal"] * s
            cost += line["PurchasePrice"] * line["Quantity"] * s
            rate = str(int(line["VatCategory"])) + "%"
            vat_by_rate[rate] = vat_by_rate.get(rate, 0.0) + line["VatTotal"] * s
    return {
        "net_value": round(net, 2),
        "vat_total": round(vat, 2),
        "vat_by_rate": {rate: round(v, 2) for rate, v in sorted(vat_by_rate.items(), reverse=True)},
        "gross_value": round(net + vat, 2),
        "cost": round(cost, 2),
        "gross_profit": round(net - cost, 2),
    }

def top_items(date_from=None, date_to=None, metric="quantity", limit=5, best=True):
    """Items ranked by net quantity or net revenue; best=False gives the lowest ones."""
    if metric not in ("quantity", "revenue"):
        raise ValueError("metric must be 'quantity' or 'revenue'")
    items = {}
    for d in documents_in(date_from, date_to):
        s = sign(d)
        if s == 0:
            continue
        for line in d["Details"]:
            item = items.setdefault(line["Code"], {"code": line["Code"], "description": line["Description"],
                                                   "quantity": 0.0, "revenue": 0.0})
            item["quantity"] += line["Quantity"] * s
            item["revenue"] += line["NetTotal"] * s
    ranked = sorted(items.values(), key=lambda i: i[metric], reverse=best)   # best=True: highest first
    result = ranked[:limit]
    for i in result:
        i["revenue"] = round(i["revenue"], 2)
    return result


def price_range(item, date_from=None, date_to=None):
    """Highest and lowest selling price (after discount) for items matching a code or description."""
    needle = item.strip().upper()
    found = {}
    for d in documents_in(date_from, date_to):
        if d["InvoiceType"] != "1.1" or is_cancelled(d):   # only active sales, not refunds
            continue
        for line in d["Details"]:
            if needle != line["Code"] and needle not in line["Description"].upper():
                continue
            sale = {"price": round(line["NetTotal"] / line["Quantity"], 2),   # price after discount
                    "document": d["Series"] + " " + d["Number"],
                    "customer": d["CounterParty"]["Name"],
                    "date": d["IssueDate"][:10]}
            entry = found.setdefault(line["Code"], {"code": line["Code"], "description": line["Description"],
                                                    "max": sale, "min": sale})
            if sale["price"] > entry["max"]["price"]:
                entry["max"] = sale
            if sale["price"] < entry["min"]["price"]:
                entry["min"] = sale
    return sorted(found.values(), key=lambda e: e["code"])   # empty list = item not found

def no_profit_items(date_from=None, date_to=None):
    """Items sold at or below purchase price on active sales invoices, with the total loss."""
    items = {}
    for d in documents_in(date_from, date_to):
        if d["InvoiceType"] != "1.1" or is_cancelled(d):
            continue
        for line in d["Details"]:
            cost = line["PurchasePrice"] * line["Quantity"]
            if line["NetTotal"] > cost:
                continue   # profitable line
            item = items.setdefault(line["Code"], {"code": line["Code"], "description": line["Description"],
                                                   "lines": 0, "quantity": 0.0, "loss": 0.0})
            item["lines"] += 1
            item["quantity"] += line["Quantity"]
            item["loss"] += cost - line["NetTotal"]
    result = sorted(items.values(), key=lambda i: -i["loss"])
    for i in result:
        i["loss"] = round(i["loss"], 2)
    return result