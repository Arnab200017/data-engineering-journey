
from pathlib import Path

data_file = Path(__file__).resolve().parents[2] / "ostad-de-bootcamp" / "module-02" / "data" / "raw_sales.txt"
print(data_file)

data = data_file.read_text(encoding="utf-8")
print(data)

totals = {}
counts = {}

def taka(amount):
    return f"৳ {amount:,.2f}"

def clean_amount(text):
    amount_text = text.replace("৳", "").replace(",", "").strip()
    return float(amount_text)

for line in data.splitlines():
    parts = line.split(";")

    order = parts[0].strip().upper()

    amount = clean_amount(parts[5])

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
    print(f"{payment:<20} {counts[payment]} টা   {taka(amount)}")

grand_total = sum(totals.values())
print(f"\nIN TOTAL: {taka(grand_total)}")
