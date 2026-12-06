import json
import time
import csv
import logging

from abc import ABC, abstractmethod
from pathlib import Path
from datetime import date


# ==================================================
# 1. FILE AND FOLDER PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# 2. ABSTRACT CLASSES
# ==================================================

class Extractor(ABC):

    @abstractmethod
    def extract(self):
        pass


class Transformer(ABC):

    def __init__(self):
        self.rejected = []

    @abstractmethod
    def transform(self, records):
        pass


class Loader(ABC):

    @abstractmethod
    def load(self, records):
        pass


# ==================================================
# 3. CUSTOM EXCEPTION CLASSES
# ==================================================

class BadRecordError(Exception):
    """Parent exception for invalid records."""


class MissingFieldError(BadRecordError):
    """Raised when a required field is missing."""


class BadValueError(BadRecordError):
    """Raised when a field contains an invalid value."""


class DuplicateOrderError(BadRecordError):
    """Raised when an order ID is repeated."""


# ==================================================
# 4. VALIDATE AND CLEAN ONE ROW
# ==================================================

def parse_row(row, seen_ids):
    """Validate one sales row and return a clean dictionary."""

    # Check 1: Exactly 8 columns
    if len(row) != 8:
        raise MissingFieldError(
            "Row must contain exactly 8 columns."
        )

    # Remove extra spaces
    row = [value.strip() for value in row]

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

    # Check 5: Order date must be valid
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

    # Return cleaned record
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


# ==================================================
# 5. CSV EXTRACTOR
# ==================================================

class CsvExtractor(Extractor):
    """Read sales records from a CSV file."""

    def __init__(self, file_path):
        self.file_path = file_path
        self.rows_read = 0

    def extract(self):
        records = []

        with open(
            self.file_path,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.reader(file)

            # Skip header
            next(reader, None)

            # Keep original line numbers
            for line_no, row in enumerate(reader, start=2):
                records.append((line_no, row))

        self.rows_read = len(records)

        return records

# ==================================================
# LEVEL 3: FLAKY CSV EXTRACTOR
# ==================================================

class TransientError(Exception):
    """Raised when a temporary extraction problem occurs."""


class FlakyCsvExtractor(CsvExtractor):
    """Simulate temporary extraction failures."""

    def __init__(self, file_path):
        super().__init__(file_path)
        self.attempts = 0

    def extract(self):
        self.attempts += 1

        if self.attempts <= 2:
            raise TransientError(
                f"Temporary extraction failure: attempt {self.attempts}"
            )

        print(f"Extraction succeeded on attempt {self.attempts}.")
        return super().extract()
 # ==================================================
# LEVEL 3: RETRYING EXTRACTOR
# ==================================================

class RetryingExtractor(Extractor):
    """Retry extraction when a temporary error occurs."""

    def __init__(self, inner_extractor, max_attempts=4):
        self.inner_extractor = inner_extractor
        self.max_attempts = max_attempts
        self.rows_read = 0

    def extract(self):

        for attempt in range(1, self.max_attempts + 1):

            try:
                records = self.inner_extractor.extract()
                self.rows_read = self.inner_extractor.rows_read
                return records

            except TransientError as exc:

                if attempt == self.max_attempts:
                    raise

                wait_time = 0.1 * (2 ** (attempt - 1))

                print(
                    f"Attempt {attempt} failed: {exc}. "
                    f"Retrying in {wait_time:.1f} seconds..."
                )

                time.sleep(wait_time)

# ==================================================
# 6. WEEK TRANSFORMER
# ==================================================

class WeekTransformer(Transformer):
    """Validate records and separate clean and rejected rows."""

    def __init__(self):
        super().__init__()
        self.seen_ids = set()

    def transform(self, records):

        clean_records = []
        self.rejected = []

        for line_no, row in records:

            try:
                record = parse_row(row, self.seen_ids)

            except BadRecordError as exc:

                self.rejected.append({
                    "line_no": line_no,
                    "error_type": type(exc).__name__,
                    "reason": str(exc)
                })

            else:
                self.seen_ids.add(record["order_id"])
                clean_records.append(record)

        return clean_records, self.rejected


# ==================================================
# 7. CSV LOADER
# ==================================================

class CsvLoader(Loader):
    """Save clean records into a CSV file."""

    def __init__(self, file_path):
        self.file_path = file_path

    def load(self, records):

        fieldnames = [
            "order_id",
            "order_date",
            "customer_name",
            "item_name",
            "quantity",
            "amount",
            "payment",
            "status"
        ]

        with open(
            self.file_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )

            writer.writeheader()
            writer.writerows(records)

        print("Clean records saved:", self.file_path)


# ==================================================
# 8. REJECT LOADER
# ==================================================

class RejectLoader(Loader):
    """Save rejected records into a CSV file."""

    def __init__(self, file_path):
        self.file_path = file_path

    def load(self, records):

        fieldnames = [
            "line_no",
            "error_type",
            "reason"
        ]

        with open(
            self.file_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )

            writer.writeheader()
            writer.writerows(records)

        print("Rejected records saved:", self.file_path)

# ==================================================
# LEVEL 3: JSON LOADER
# ==================================================

class JsonLoader(Loader):
    """Save clean records into a JSON file."""

    def __init__(self, file_path):
        self.file_path = file_path

    def load(self, records):

        with open(
            self.file_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                records,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("JSON records saved:", self.file_path)


# ==================================================
# 9. PIPELINE
# ==================================================

class Pipeline:
    """Connect extractor, transformer and loaders."""

    def __init__(
        self,
        extractor,
        transformer,
        loaders,
        reject_loader
    ):
        self.extractor = extractor
        self.transformer = transformer
        self.loaders = loaders
        self.reject_loader = reject_loader

    def run(self):

        # Extract
        records = self.extractor.extract()

        # Transform
        clean_records, rejected_records = (
            self.transformer.transform(records)
        )

        # Load clean records
        for loader in self.loaders:
            loader.load(clean_records)

        # Load rejected records
        self.reject_loader.load(rejected_records)

        # Calculate summary
        cancelled_count = sum(
            1 for record in clean_records
            if record["status"] == "cancelled"
        )

        sales_amount = sum(
            record["amount"]
            for record in clean_records
            if record["status"] != "cancelled"
        )

        rejected_count = len(rejected_records)

        failure_rate = (
            rejected_count / self.extractor.rows_read * 100
            if self.extractor.rows_read > 0
            else 0
        )

        # Print summary
        print("\n========== ETL PIPELINE SUMMARY ==========")

        print("Total records:", self.extractor.rows_read)
        print("Clean records:", len(clean_records))
        print("Cancelled records:", cancelled_count)
        print("Rejected records:", rejected_count)
        print(f"Sales amount: Tk {sales_amount:.2f}")
        print(f"Failure rate: {failure_rate:.1f}%")

        if failure_rate > 5:
            print("ABOVE LIMIT - check before publishing")
        else:
            print("WITHIN LIMIT")


# ==================================================
# 10. RUN PIPELINE
# ==================================================

if __name__ == "__main__":

    input_file = BASE_DIR / "sales_week3_dirty.csv"

    flaky_extractor = FlakyCsvExtractor(input_file)

    retrying_extractor = RetryingExtractor(
        inner_extractor=flaky_extractor,
        max_attempts=4
    )

    transformer = WeekTransformer()

    clean_csv_loader = CsvLoader(
        OUTPUT_DIR / "orders_week3_clean.csv"
    )

    json_loader = JsonLoader(
        OUTPUT_DIR / "orders_week3_clean.json"
    )

    reject_loader = RejectLoader(
        OUTPUT_DIR / "rejected.csv"
    )

    pipeline = Pipeline(
        extractor=retrying_extractor,
        transformer=transformer,
        loaders=[
            clean_csv_loader,
            json_loader
        ],
        reject_loader=reject_loader
    )

    pipeline.run()