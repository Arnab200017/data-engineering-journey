
from pathlib import Path

data_file = Path(__file__).resolve().parents[2] / "ostad-de-bootcamp" / "module-02" / "data" / "raw_sales.txt"
print(data_file)

data = data_file.read_text(encoding="utf-8")
print(data)

totals = {}
counts = {}

for line in data.splitlines():
    parts = line.split(";")

    order = parts[0].strip().upper()

    amount_text = parts[5].replace("৳", "").replace(",", "").strip()
    amount = float(amount_text)

    payment = parts[6].strip().lower()
    status = parts[7].strip().lower()

    if status == "cancelled":
        continue

    if payment not in totals:
        totals[payment] = 0
        counts[payment] = 0

    totals[payment] += amount
    counts[payment] += 1

    print("OrderID:", order)
    print("Amount:", amount)
    print("Payment:", payment)
    print("Status:", status)
    print("----------------")

for payment, amount in totals.items():
    print(f"{payment:<20} {counts[payment]} টা   ৳ {amount:,.2f}")

grand_total = sum(totals.values())
print(f"\nIN TOTAL: ৳ {grand_total:,.2f}")
