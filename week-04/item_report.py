
from pathlib import Path
import sales_tools

DATA_FILE = Path(r"E:\Ostad Data Engineering\ostad-de-bootcamp\module-04\data\raw_sales_week2.txt")


def parse_record(raw):
    parts = raw.split(";")

    return {
        "order_id": sales_tools.clean_id(parts[0]),
        "order_date": parts[1].strip(),
        "customer_name": sales_tools.clean_name(parts[2]),
        "item_name": parts[3].strip(),
        "quantity": int(parts[4].strip()),
        "amount": sales_tools.clean_amount(parts[5]),
        "payment": parts[6].strip().lower(),
        "status": parts[7].strip().lower(),
    }


def totals_by(records, key):
    totals = {}
    counts = {}

    for rec in records:
        name = rec[key]

        totals[name] = totals.get(name, 0.0) + rec["amount"]
        counts[name] = counts.get(name, 0) + 1

    return totals, counts


lines = DATA_FILE.read_text(encoding="utf-8").splitlines()

records = []
cancelled = 0

for line in lines:
    rec = parse_record(line)

    if sales_tools.is_cancelled(rec["status"]):
        cancelled += 1
        continue

    records.append(rec)


print("Total lines:", len(lines))
print("Cancelled:", cancelled)
print("Counted:", len(records))

totals, counts = totals_by(records, "item_name")

grand_total = sum(totals.values())
top_item = max(totals, key=totals.get)

print("\nপণ্য ধরে হিসাব")

for name in sorted(totals):
    print(f"{name:<22} {counts[name]}টা   {sales_tools.taka(totals[name])}")

print(f"{'সব মিলিয়ে':<22} {len(records)}টা   {sales_tools.taka(grand_total)}")

print("\nTop Product:", top_item, sales_tools.taka(totals[top_item]), f"({counts[top_item]} orders)")
