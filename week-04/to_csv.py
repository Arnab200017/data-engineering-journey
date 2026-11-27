
import csv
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
    totals, counts = totals_by(records, "item_name")


SUMMARY_COLUMNS = ["item_name", "orders", "total_amount"]

summary_rows = []

for name in sorted(totals):
    summary_rows.append({
        "item_name": name,
        "orders": counts[name],
        "total_amount": totals[name]
    })


OUTPUT_DIR = Path(__file__).resolve().parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "sales_week2_clean.csv"
SUMMARY_FILE = OUTPUT_DIR / "item_summary.csv"

COLUMNS = [
    "order_id",
    "order_date",
    "customer_name",
    "item_name",
    "quantity",
    "amount",
    "payment",
    "status"
]

with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as fh:
    writer = csv.DictWriter(fh, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(records)

print("Total lines:", len(lines))
print("Cancelled:", cancelled)
print("Counted:", len(records))
print("CSV file created:", OUTPUT_FILE)
print("Total records written:", len(records))



print("\nReading CSV file...")

with open(OUTPUT_FILE, "r", encoding="utf-8", newline="") as fh:
    reader = csv.DictReader(fh)
    read_records = list(reader)

print("Records read:", len(read_records))

csv_total = 0.0

for row in read_records:
    csv_total += float(row["amount"])

print("Total sales from CSV:", sales_tools.taka(csv_total))


with open(SUMMARY_FILE, "w", encoding="utf-8", newline="") as fh:
    writer = csv.DictWriter(fh, fieldnames=SUMMARY_COLUMNS)
    writer.writeheader()
    writer.writerows(summary_rows)

print("Summary CSV created:", SUMMARY_FILE)
print("Products written:", len(summary_rows))