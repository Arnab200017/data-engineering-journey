
import csv
import logging
from pathlib import Path
from datetime import date


# --------------------------------------------------
# 1. File and folder paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. Logging configuration
# --------------------------------------------------

def setup_logging():
    logger = logging.getLogger("sales_pipeline")
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers if setup_logging is called again
    if logger.handlers:
        logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s"
    )

    # Save all messages in the log file
    file_handler = logging.FileHandler(
        OUTPUT_DIR / "pipeline.log",
        mode="w",
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Show only warnings and serious errors on screen
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# --------------------------------------------------
# 3. Custom exception classes
# --------------------------------------------------

class BadRecordError(Exception):
    """Parent exception for invalid records."""


class MissingFieldError(BadRecordError):
    """Raised when a required field is missing."""


class BadValueError(BadRecordError):
    """Raised when a field contains an invalid value."""


class DuplicateOrderError(BadRecordError):
    """Raised when an order ID is repeated."""


# --------------------------------------------------
# 4. Validate and clean one CSV row
# --------------------------------------------------

def parse_row(row, seen_ids):
    # Check 1: Exactly 8 columns
    if len(row) != 8:
        raise MissingFieldError(
            "Row must contain exactly 8 columns."
        )

    # Remove extra spaces from every field
    row = [value.strip() for value in row]

    # Assign column values to meaningful variables
    (
        order_id,
        order_date,
        customer_name,
        item_name,
        quantity,
        amount,
        payment,
        status
    ) = row

    # Check 2: Order ID must not be empty
    if not order_id:
        raise MissingFieldError("Order ID is empty.")

    # Check 3: Customer name must not be empty
    if not customer_name:
        raise MissingFieldError("Customer name is empty.")

    # Check 4: Order ID must be unique
    if order_id in seen_ids:
        raise DuplicateOrderError(
            f"Duplicate order ID: {order_id}"
        )

    # Check 5: Order date must be a real YYYY-MM-DD date
    try:
        date.fromisoformat(order_date)
    except ValueError:
        raise BadValueError(
            f"Invalid order date: {order_date}"
        )

    # Check 6: Quantity must be a whole number above zero
    try:
        quantity = int(quantity)

        if quantity <= 0:
            raise ValueError

    except ValueError:
        raise BadValueError(
            f"Invalid quantity: {row[4]}"
        )

    # Check 7: Amount must be numeric
    try:
        amount = float(amount)

    except ValueError:
        raise BadValueError(
            f"Invalid amount: {row[5]}"
        )

    # Check 8: Payment method must be allowed
    allowed_payments = {
        "bkash",
        "nagad",
        "rocket",
        "card",
        "cash on delivery"
    }

    if payment.lower() not in allowed_payments:
        raise BadValueError(
            f"Invalid payment method: {payment}"
        )

    # Return the cleaned record
    return {
        "order_id": order_id,
        "order_date": order_date,
        "customer_name": customer_name,
        "item_name": item_name,
        "quantity": quantity,
        "amount": amount,
        "payment": payment.lower(),
        "status": status.lower()
    }


# --------------------------------------------------
# 5. Main pipeline
# --------------------------------------------------

def main():
    logger = setup_logging()

    input_file = BASE_DIR / "sales_week3_dirty.csv"

    good_records = []
    rejected_records = []
    seen_ids = set()

    total_rows = 0
    cancelled_count = 0
    sales_amount = 0.0

    # Read the input CSV file
    with open(
        input_file,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.reader(file)

        # Skip the header
        next(reader, None)

        for line_no, row in enumerate(reader, start=2):
            total_rows += 1

            logger.debug(
                "Checking line %s: %s",
                line_no,
                row
            )

            try:
                record = parse_row(row, seen_ids)

            except BadRecordError as exc:
                rejected_records.append({
                    "line_no": line_no,
                    "error_type": type(exc).__name__,
                    "reason": str(exc)
                })

                logger.error(
                    "Line %s rejected: %s",
                    line_no,
                    exc
                )

            else:
                seen_ids.add(record["order_id"])
                good_records.append(record)

                # Cancelled orders are valid but not counted in sales
                if record["status"] == "cancelled":
                    cancelled_count += 1

                else:
                    sales_amount += record["amount"]

    # --------------------------------------------------
    # 6. Save rejected records
    # --------------------------------------------------

    rejected_file = OUTPUT_DIR / "rejected.csv"

    with open(
        rejected_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        fieldnames = [
            "line_no",
            "error_type",
            "reason"
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rejected_records)

    logger.info(
        "Rejected records saved: %s",
        rejected_file
    )

    # --------------------------------------------------
    # 7. Calculate summary and failure rate
    # --------------------------------------------------

    rejected_count = len(rejected_records)
    good_count = len(good_records)

    failure_rate = (
        rejected_count / total_rows * 100
        if total_rows > 0
        else 0
    )

    print("\n========== SALES PIPELINE SUMMARY ==========")

    print(f"Total rows     : {total_rows}")
    print(
        f"Good rows      : {good_count} "
        f"(of which cancelled: {cancelled_count})"
    )
    print(f"Rejected rows  : {rejected_count}")
    print(f"Sales amount   : Tk {sales_amount:.2f}")
    print(f"Failure rate   : {failure_rate:.1f}% (limit 5%)")

    if failure_rate > 5:
        print(
            "ABOVE LIMIT - check before publishing"
        )

        logger.warning(
            "Failure rate %.1f%% is above the 5%% limit.",
            failure_rate
        )

    else:
        print("WITHIN LIMIT")


# --------------------------------------------------
# 8. Run the program
# --------------------------------------------------

if __name__ == "__main__":
    main()
