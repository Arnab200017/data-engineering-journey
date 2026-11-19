
from pathlib import Path
import my_tools

data_file = Path(__file__).resolve().parents[2] / "ostad-de-bootcamp" / "module-02" / "data" / "raw_sales.txt"

lines = my_tools.read_lines(data_file)

totals = {}
counts = {}
orders = []

for line in lines:
    parts = line.split(";")

    order = parts[0].strip().upper()

    amount = my_tools.clean_amount(parts[5])

    payment = parts[6].strip().lower()
    status = parts[7].strip().lower()

    if status == "cancelled":
        continue

    if payment not in totals:
        totals[payment] = 0
        counts[payment] = 0

    totals[payment] += amount
    counts[payment] += 1

    orders.append((order, amount, payment, status))

for order, amount, payment, status in orders:
    print("OrderID:", order)
    print("Amount:", amount)
    print("Payment:", payment)
    print("Status:", status)
    print("----------------")

print("Payment-wise Report (Cancelled Orders Excluded)")

for payment, amount in totals.items():
    print(f"{payment:<20} {counts[payment]} টা   {my_tools.taka(amount)}")

grand_total = sum(totals.values())
print(f"\nIN TOTAL: {my_tools.taka(grand_total)}")
