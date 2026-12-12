#!/usr/bin/env python3
"""
Module 6 assignment — starter

Copy this into your own repo and work there:

    cp module-06/assignments/module-06-starter.py week-06/report.py

It runs as-is, but ignores every flag — the ranking is hard-coded to
top 5 items by revenue. Your job is to make the flags real.

Work in this order and run the script after each step:

    Level 1   TODO 1, 2, 3
    Level 2   TODO 4, 5, 6
    Level 3   TODO 7, 8

Needs:  pip install -r module-06/requirements.txt
"""

import argparse
import csv
import logging
import os
import sys
from datetime import date
import yaml
from dotenv import load_dotenv
import json
import io

VERSION = "0.1.0"

# These four are your Layer 1. Leave them here — you will be merging
# config.yaml, the environment and the flags on top of them.
DEFAULTS = {
    "source": "module-06/data/sales_week3.csv",
    "top": 5,
    "by": "revenue",
    "group": "item",
}

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]

GROUP_COLUMN = {
    "item": "item_name",
    "customer": "customer_name",
    "payment": "payment",
}

log = logging.getLogger("report")


class BadRecordError(Exception):
    """This row cannot be used."""


def setup_logging(level_name):
    log.setLevel(logging.DEBUG)
    log.handlers.clear()
    to_screen = logging.StreamHandler()
    to_screen.setLevel(getattr(logging, level_name))
    to_screen.setFormatter(logging.Formatter("   %(levelname)-8s %(message)s"))
    log.addHandler(to_screen)


def parse_row(row):
    """Given to you — same validation as Module 5."""
    if len(row) != len(COLUMNS):
        raise BadRecordError(f"expected {len(COLUMNS)} fields, got {len(row)}")

    rec = {}
    for name, value in zip(COLUMNS, row):
        rec[name] = value.strip()

    if not rec["order_id"]:
        raise BadRecordError("order_id is empty")

    try:
        date.fromisoformat(rec["order_date"])
    except ValueError as err:
        raise BadRecordError(f"bad date: {rec['order_date']!r}") from err

    try:
        rec["quantity"] = int(rec["quantity"])
    except ValueError as err:
        raise BadRecordError(
            f"quantity is not a number: {rec['quantity']!r}") from err

    if rec["quantity"] <= 0:
        raise BadRecordError(f"quantity is zero or negative: {rec['quantity']}")

    try:
        rec["amount"] = float(rec["amount"])
    except ValueError as err:
        raise BadRecordError(f"amount is not a number: {rec['amount']!r}") from err

    return rec


# ------------------------------------------------------------------
# TODO 2 — skip the cancelled rows
#
# read_rows currently keeps every row that parses, cancelled included.
# Add an include_cancelled argument. When it is False, skip any row
# whose status is not "delivered" — but still count how many there
# were, so the summary line can report it.
#
# Return (kept, dropped_count, cancelled_count).
# ------------------------------------------------------------------

def read_rows(path, include_cancelled=False):
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))

    kept = []
    dropped = 0
    cancelled = 0

    for offset, row in enumerate(rows[1:]):
        line_no = offset + 2

        try:
            rec = parse_row(row)
        except BadRecordError as err:
            dropped = dropped + 1
            log.error("line %d dropped — %s", line_no, err)
            continue

        if rec["status"].lower() == "cancelled":
            cancelled = cancelled + 1

            if not include_cancelled:
                continue

        kept.append(rec)

    return kept, dropped, cancelled



# ------------------------------------------------------------------
# TODO 3 — make group and by real
#
# Right now this always groups by item_name and always sums amount.
# Use GROUP_COLUMN[group] to pick the column, and sum "amount" for
# revenue or "quantity" for quantity.
#
# Keep the two-key sort. Sorting on the value alone means tied rows
# can swap places between runs, which makes your output impossible
# to diff or test.
# ------------------------------------------------------------------

def rank(records, group, by, top):
    totals = {}

    # Select the correct grouping column
    column = GROUP_COLUMN[group]

    # Select the correct calculation
    if by == "revenue":
        value_column = "amount"
    else:
        value_column = "quantity"

    # Calculate totals
    for rec in records:
        key = rec[column]
        totals[key] = totals.get(key, 0) + rec[value_column]

    # Prepare ranking results
    pairs = []
    for key in totals:
        pairs.append((key, round(totals[key], 2)))

    # Highest value first, alphabetical order for ties
    pairs.sort(key=lambda pair: (-pair[1], pair[0]))

    return pairs[:top]

def as_table(pairs, group, by):
    lines = [f"{'rank':>4}  {group:<22}{by:>9}"]
    for index, pair in enumerate(pairs, start=1):
        name, value = pair
        cell = f"{value:>9.2f}" if by == "revenue" else f"{value:>9d}"
        lines.append(f"{index:>4}  {name:<22}{cell}")
    return "\n".join(lines)

def as_json(pairs, group, by):
    rows = []

    for index, pair in enumerate(pairs, start=1):
        name, value = pair

        rows.append({
            "rank": index,
            group: name,
            by: value
        })

    return json.dumps(rows, indent=2)


def as_csv(pairs, group, by):
    output = io.StringIO()
    writer = csv.writer(output)

    # Write column names
    writer.writerow(["rank", group, by])

    # Write report rows
    for index, pair in enumerate(pairs, start=1):
        name, value = pair
        writer.writerow([index, name, value])

    return output.getvalue()


# Select the output format
RENDER = {
    "table": as_table,
    "json": as_json,
    "csv": as_csv
}

# ------------------------------------------------------------------
# TODO 7 — the other two formats
#
# Write as_json(pairs, group, by) and as_csv(pairs, group, by), then
# put all three in a dict so --format can pick one by name:
#
#     RENDER = {"table": as_table, "json": as_json, "csv": as_csv}
#     text = RENDER[args.format](pairs, group, by)
#
# A dict lookup, not an if/elif chain. Adding a fourth format should
# mean adding one function and one dict entry.
# ------------------------------------------------------------------


# ------------------------------------------------------------------
# TODO 4 — mask the key
#
# "sk-demo-0000-not-a-real-key-3f9a"  ->  "sk-demo...3f9a"
# "" or None  ->  "(not set)"
# 11 characters or fewer  ->  all stars
# ------------------------------------------------------------------

def mask(secret):
    if not secret:
        return "(not set)"

    if len(secret) <= 11:
        return "*" * len(secret)

    return secret[:7] + "..." + secret[-4:]



# ------------------------------------------------------------------
# TODO 5 — load .env and config.yaml
#
# load_env(path):  use dotenv.load_dotenv(path, override=False).
#                  A missing file is fine, not an error.
# load_yaml(path): use yaml.safe_load — NOT yaml.load. Return {} if
#                  the file is missing. Pull out only the keys you
#                  know: source, top, by, group.
# ------------------------------------------------------------------
def load_env(path):
    load_dotenv(path, override=False)
# ------------------------------------------------------------------
# TODO 6 — merge the layers, and remember where each value came from
#
# Build (settings, origin) by applying, in this order:
#     DEFAULTS            -> "default"
#     load_yaml(...)      -> "config.yaml"
#     os.environ          -> "env (REPORT_TOP)" etc.
#     the flags, if not None -> "command line"
#
# Then int() the top value, because YAML and the environment give you
# text. Reject top < 1 with a clear message and exit code 2.
# ------------------------------------------------------------------
def load_yaml(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}

    except FileNotFoundError:
        return {}

    allowed_keys = ["source", "top", "by", "group"]

    return {
        key: data[key]
        for key in allowed_keys
        if key in data
    }

# ------------------------------------------------------------------


def resolve_settings(args):
    # 1. Start with Python defaults
    settings = dict(DEFAULTS)

    origin = {
        key: "default"
        for key in settings
    }

    # 2. Load .env file
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    load_env(env_path)

    # 3. Apply YAML configuration
    yaml_settings = load_yaml(args.config)

    for key, value in yaml_settings.items():
        settings[key] = value
        origin[key] = "config.yaml"

    # 4. Apply environment variables
    env_mapping = {
        "source": "REPORT_SOURCE",
        "top": "REPORT_TOP",
        "by": "REPORT_BY",
        "group": "REPORT_GROUP",
    }

    for key, env_name in env_mapping.items():
        if env_name in os.environ:
            settings[key] = os.environ[env_name]
            origin[key] = f"env ({env_name})"

    # 5. Apply command-line arguments
    for key in ["source", "top", "by", "group"]:
        value = getattr(args, key)

        if value is not None:
            settings[key] = value
            origin[key] = "command line"

    # 6. Convert top to integer
    try:
        settings["top"] = int(settings["top"])
    except (ValueError, TypeError):
        log.error("top must be a valid integer")
        raise SystemExit(2)

    # 7. Validate top
    if settings["top"] < 1:
        log.error("top must be at least 1")
        raise SystemExit(2)

    # 8. Validate group and ranking method
    if settings["by"] not in ["revenue", "quantity"]:
        log.error("by must be revenue or quantity")
        raise SystemExit(2)

    if settings["group"] not in ["item", "customer", "payment"]:
        log.error("group must be item, customer, or payment")
        raise SystemExit(2)

    return settings, origin


    
# TODO 1 — the flags
#
# Add to the parser below:
#     --source CSV
#     --top N                 type=int
#     --by                    choices revenue, quantity
#     --group                 choices item, customer, payment
#     --include-cancelled     action="store_true"
#     --format                choices table, json, csv   default "table"
#     --out FILE
#     --config YAML           default "week-06/config.yaml"
#
# Give --source, --top, --by and --group no default at all, so that
# None can mean "the user did not type this".
# ------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="report.py",
        description="Rank ThelaGari sales by revenue or quantity.",
    )

    # Logging options
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        default="WARNING", help="how much to show on screen")

    # Version
    parser.add_argument("--version", action="version",
                        version="ThelaGari report " + VERSION)

    # Report settings
    parser.add_argument("--source", help="path to sales CSV file")
    parser.add_argument("--top", type=int, help="number of top results")
    parser.add_argument("--by", choices=["revenue", "quantity"],
                        help="ranking method")
    parser.add_argument("--group", choices=["item", "customer", "payment"],
                        help="group results by")

    # Include cancelled orders
    parser.add_argument("--include-cancelled", action="store_true",
                        help="include cancelled orders")

    # Output settings
    parser.add_argument("--format", choices=["table", "json", "csv"],
                        default="table", help="output format")
    parser.add_argument("--out", help="save report to a file")

    # Configuration file
    parser.add_argument("--config", default="week-06/config.yaml",
                        help="path to YAML configuration file")

    return parser



def main(argv=None):
    # Step 1: Read command-line arguments
    args = build_parser().parse_args(argv)

    # Step 2: Set logging level
    setup_logging(args.log_level)

    # Step 3: Load API key from .env
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    load_env(env_path)

    api_key = os.getenv("THELAGARI_API_KEY")

    # Show the masked API key, never the full key
    # Use stderr so JSON/CSV output remains clean.
    print("API key:", mask(api_key), file=sys.stderr)

    # Step 4: Load settings from all four sources
    # Priority: Default < YAML < Environment < Command line
    try:
        settings, origin = resolve_settings(args)
    except SystemExit as err:
        return err.code

    # Step 5: Show where each setting came from (DEBUG only)
    for key, value in settings.items():
        log.debug("%s = %s (from %s)", key, value, origin[key])

    # Step 6: Check whether the CSV file exists
    if not os.path.exists(settings["source"]):
        print(
            "source file not found: " + settings["source"],
            file=sys.stderr
        )
        return 2

    # Step 7: Read and validate CSV records
    # Invalid rows are dropped.
    # Cancelled rows are included only when the flag is provided.
    records, dropped, cancelled = read_rows(
        settings["source"],
        args.include_cancelled
    )

    # Step 8: Calculate the ranking
    pairs = rank(
        records,
        settings["group"],
        settings["by"],
        settings["top"]
    )

    # Step 9: Generate the report in the selected format
    # Supported formats: table, JSON and CSV
    report_text = RENDER[args.format](
        pairs,
        settings["group"],
        settings["by"]
    )

    # Step 10: Save the report to a file if --out is provided
    if args.out:
        try:
            with open(
                args.out,
                "w",
                encoding="utf-8",
                newline=""
            ) as file:
                file.write(report_text)

        except OSError as err:
            print(
                f"Could not write output file: {err}",
                file=sys.stderr
            )
            return 2

    # Otherwise, display the report on the screen
    else:
        print(report_text)

    # Step 11: Calculate total revenue
    total = round(
        sum(rec["amount"] for rec in records),
        2
    )

    # Step 12: Prepare the human-readable summary
    summary = (
        f"{len(records)} rows counted | {dropped} dropped | "
        f"{cancelled} cancelled | total BDT {total:.2f}"
    )

    # Step 13: Display the summary
    # For JSON and CSV, use stderr to keep stdout machine-readable.
    # If --out is used, display the summary on the screen.
    if args.out or args.format == "table":
        print("\n" + summary)
    else:
        print(summary, file=sys.stderr)

    # Step 14: Return the program's exit code
    #
    # 0 = Success: No invalid rows were found.
    # 1 = Partial success: Report generated, but some rows were dropped.
    # 2 = Error: Invalid settings or file/output error.
    #
    # Other programs can use these codes to check the result.

    if dropped > 0:
        return 1

    return 0



# Run main() when this Python file is executed directly
if __name__ == "__main__":
    raise SystemExit(main())
