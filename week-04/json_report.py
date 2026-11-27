import csv
import json
from pathlib import Path

CSV_FILE = Path(__file__).resolve().parent / "output" / "sales_week2_clean.csv"

with open(CSV_FILE, "r", encoding="utf-8", newline="") as fh:
    reader = csv.DictReader(fh)
    records = list(reader)

print("Records loaded:", len(records))



product_summary = {}

for rec in records:
    item = rec["item_name"]
    amount = float(rec["amount"])

    if item not in product_summary:
        product_summary[item] = {
            "orders": 0,
            "total_amount": 0.0
        }

    product_summary[item]["orders"] += 1
    product_summary[item]["total_amount"] += amount

print("Products found:", len(product_summary))




grand_total = sum(
    product["total_amount"]
    for product in product_summary.values()
)

top_product = max(
    product_summary,
    key=lambda item: product_summary[item]["total_amount"]
)

print("Grand Total:", grand_total)
print("Top Product:", top_product)


report = {
    "total_records": len(records),
    "total_products": len(product_summary),
    "grand_total": round(grand_total, 2),
    "top_product": top_product,
    "product_summary": product_summary
}

JSON_FILE = Path(__file__).resolve().parent / "output" / "sales_report.json"

with open(JSON_FILE, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=4, ensure_ascii=False)

print("JSON report created:", JSON_FILE)


print("\nReading JSON report...")

with open(JSON_FILE, "r", encoding="utf-8") as fh:
    loaded_report = json.load(fh)

print("Total records:", loaded_report["total_records"])
print("Total products:", loaded_report["total_products"])
print("Grand total:", loaded_report["grand_total"])
print("Top product:", loaded_report["top_product"])