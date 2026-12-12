#!/usr/bin/env python3
"""
Module 6 — ThelaGari sales reporting tool.

Run from the project root:
    python week-06/report.py
    python week-06/report.py --by quantity --top 3
    python week-06/report.py --group payment --format json
    python week-06/report.py --format csv --out week-06/top_items.csv
"""

import argparse
import csv
import io
import json
import logging
import os
import sys
from datetime import date

import yaml
from dotenv import load_dotenv


VERSION = "1.0.0"

# Lowest-priority settings. YAML, environment variables and CLI flags
# can override these values.
DEFAULTS = {
    "source": "module-06/data/sales_week3.csv",
    "top": 5,
    "by": "revenue",
    "group": "item",
}

COLUMNS = [
    "order_id",
    "order_date",
    "customer_name",
    "item_name",
    "quantity",
    "amount",
    "payment",
    "status",
]

GROUP_COLUMN = {
    "item": "item_name",
    "customer": "customer_name",
    "payment": "payment",
}

log = logging.getLogger("report")


class BadRecordError(Exception):
    """Raised when a CSV row contains invalid data."""


class SettingsError(Exception):
    """Raised when configuration settings are invalid."""


def setup_logging(level_name):
    """Send log messages to stderr at the requested level."""
    log.setLevel(logging.DEBUG)
    log.handlers.clear()
    log.propagate = False

    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(getattr(logging, level_name))
    handler.setFormatter(
        logging.Formatter("   %(levelname)-8s %(message)s")
    )
    log.addHandler(handler)


def parse_row(row):
    """Validate one CSV row and convert numeric fields."""
    if len(row) != len(COLUMNS):
        raise BadRecordError(
            f"expected {len(COLUMNS)} fields, got {len(row)}"
        )

    record = {
        name: value.strip()
        for name, value in zip(COLUMNS, row)
    }

    if not record["order_id"]:
        raise BadRecordError("order_id is empty")

    try:
        date.fromisoformat(record["order_date"])
    except ValueError as err:
        raise BadRecordError(
            f"bad date: {record['order_date']!r}"
        ) from err

    try:
        record["quantity"] = int(record["quantity"])
    except ValueError as err:
        raise BadRecordError(
            f"quantity is not a number: {record['quantity']!r}"
        ) from err

    if record["quantity"] <= 0:
        raise BadRecordError(
            f"quantity is zero or negative: {record['quantity']}"
        )

    try:
        record["amount"] = float(record["amount"])
    except ValueError as err:
        raise BadRecordError(
            f"amount is not a number: {record['amount']!r}"
        ) from err

    return record


def read_rows(path, include_cancelled=False):
    """
    Read and validate CSV rows.

    By default, keep delivered rows only. When include_cancelled is True,
    keep all valid statuses. Return kept rows, invalid-row count and
    cancelled-row count.
    """
    kept = []
    dropped = 0
    cancelled = 0

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        next(reader, None)  # Skip the CSV header.

        for line_no, row in enumerate(reader, start=2):
            try:
                record = parse_row(row)
            except BadRecordError as err:
                dropped += 1
                log.error("line %d dropped — %s", line_no, err)
                continue

            status = record["status"].strip().lower()

            if status == "cancelled":
                cancelled += 1

            # The assignment says to keep delivered rows by default.
            if not include_cancelled and status != "delivered":
                continue

            kept.append(record)

    return kept, dropped, cancelled


def rank(records, group, by, top):
    """Group records, total revenue/quantity and return the top results."""
    column = GROUP_COLUMN[group]
    value_column = "amount" if by == "revenue" else "quantity"

    totals = {}
    for record in records:
        key = record[column]
        totals[key] = totals.get(key, 0) + record[value_column]

    pairs = [
        (key, round(value, 2))
        for key, value in totals.items()
    ]

    # Highest total first; alphabetical order breaks ties consistently.
    pairs.sort(key=lambda pair: (-pair[1], pair[0]))
    return pairs[:top]


def as_table(pairs, group, by):
    """Render the report as a readable text table."""
    lines = [f"{'rank':>4}  {group:<22}{by:>9}"]

    for index, (name, value) in enumerate(pairs, start=1):
        if by == "revenue":
            cell = f"{value:>9.2f}"
        else:
            cell = f"{value:>9d}"

        lines.append(f"{index:>4}  {name:<22}{cell}")

    return "\n".join(lines)


def as_json(pairs, group, by):
    """Render the report as JSON."""
    rows = []

    for index, (name, value) in enumerate(pairs, start=1):
        rows.append({
            "rank": index,
            group: name,
            by: value,
        })

    return json.dumps(rows, indent=2)


def as_csv(pairs, group, by):
    """Render the report as CSV text."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["rank", group, by])

    for index, (name, value) in enumerate(pairs, start=1):
        writer.writerow([index, name, value])

    return output.getvalue()


# Select the output function by name.
RENDER = {
    "table": as_table,
    "json": as_json,
    "csv": as_csv,
}


def mask(secret):
    """Hide most of an API key before displaying it."""
    if not secret:
        return "(not set)"

    if len(secret) <= 11:
        return "*" * len(secret)

    return secret[:7] + "..." + secret[-4:]


def load_env(path):
    """Load .env values without overriding existing environment values."""
    load_dotenv(path, override=False)


def load_yaml(path):
    """Load only supported settings from YAML; a missing file is allowed."""
    try:
        with open(path, encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except FileNotFoundError:
        return {}
    except (OSError, yaml.YAMLError) as err:
        raise SettingsError(f"could not read config file: {err}") from err

    if data is None:
        return {}

    if not isinstance(data, dict):
        raise SettingsError("config file must contain a YAML mapping")

    allowed_keys = {"source", "top", "by", "group"}
    return {
        key: value
        for key, value in data.items()
        if key in allowed_keys
    }


def resolve_settings(args):
    """
    Merge settings in this priority order:
    defaults < YAML < environment variables < command-line arguments.
    Also record the origin of each final setting for DEBUG logging.
    """
    settings = dict(DEFAULTS)
    origin = {key: "default" for key in settings}

    yaml_settings = load_yaml(args.config)
    for key, value in yaml_settings.items():
        settings[key] = value
        origin[key] = "config.yaml"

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

    for key in ("source", "top", "by", "group"):
        value = getattr(args, key)
        if value is not None:
            settings[key] = value
            origin[key] = "command line"

    # Convert top safely. Do not accept booleans or fractional numbers.
    top_value = settings["top"]
    if isinstance(top_value, bool):
        raise SettingsError("top must be a whole number")

    try:
        top = int(top_value)
    except (TypeError, ValueError) as err:
        raise SettingsError("top must be a valid integer") from err

    if isinstance(top_value, float) and not top_value.is_integer():
        raise SettingsError("top must be a whole number")

    if isinstance(top_value, str) and str(top) != top_value.strip():
        raise SettingsError("top must be a whole number")

    settings["top"] = top

    if settings["top"] < 1:
        raise SettingsError("top must be at least 1")

    if not isinstance(settings["source"], str) or not settings["source"].strip():
        raise SettingsError("source must be a non-empty file path")

    if settings["by"] not in ("revenue", "quantity"):
        raise SettingsError("by must be revenue or quantity")

    if settings["group"] not in ("item", "customer", "payment"):
        raise SettingsError("group must be item, customer, or payment")

    return settings, origin


def build_parser():
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="report.py",
        description="Rank ThelaGari sales by revenue or quantity.",
    )

    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="WARNING",
        help="how much log information to show",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="ThelaGari report " + VERSION,
    )

    # No defaults here: None means the user did not provide the flag.
    parser.add_argument("--source", help="path to sales CSV file")
    parser.add_argument("--top", type=int, help="number of top results")
    parser.add_argument(
        "--by",
        choices=["revenue", "quantity"],
        help="ranking method",
    )
    parser.add_argument(
        "--group",
        choices=["item", "customer", "payment"],
        help="group results by",
    )

    parser.add_argument(
        "--include-cancelled",
        action="store_true",
        help="include cancelled and other non-delivered rows",
    )
    parser.add_argument(
        "--format",
        choices=["table", "json", "csv"],
        default="table",
        help="report output format",
    )
    parser.add_argument("--out", help="save report to a file")
    parser.add_argument(
        "--config",
        default="week-06/config.yaml",
        help="path to YAML configuration file",
    )

    return parser


def main(argv=None):
    """Run the report and return the required exit code."""
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)

    # Load .env once. Existing environment variables take priority.
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    load_env(env_path)

    api_key = os.getenv("THELAGARI_API_KEY")
    print("API key:", mask(api_key), file=sys.stderr)

    # Resolve defaults, YAML, environment and CLI settings.
    try:
        settings, origin = resolve_settings(args)
    except SettingsError as err:
        log.error("%s", err)
        return 2

    for key, value in settings.items():
        log.debug("%s = %s (from %s)", key, value, origin[key])

    # Read and validate the source CSV.
    try:
        records, dropped, cancelled = read_rows(
            settings["source"],
            args.include_cancelled,
        )
    except OSError as err:
        print(f"could not read source file: {err}", file=sys.stderr)
        return 2

    # Create the requested ranking and render it.
    pairs = rank(
        records,
        settings["group"],
        settings["by"],
        settings["top"],
    )
    report_text = RENDER[args.format](
        pairs,
        settings["group"],
        settings["by"],
    )

    # Save to --out when provided; otherwise print the report.
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8", newline="") as file:
                file.write(report_text)
        except OSError as err:
            print(f"could not write output file: {err}", file=sys.stderr)
            return 2
    else:
        print(report_text)

    total_revenue = round(
        sum(record["amount"] for record in records),
        2,
    )
    summary = (
        f"{len(records)} rows counted | {dropped} dropped | "
        f"{cancelled} cancelled | total BDT {total_revenue:.2f}"
    )

    # Keep JSON/CSV stdout clean when no output file was requested.
    if args.out or args.format == "table":
        print("\n" + summary)
    else:
        print(summary, file=sys.stderr)

    # 0 = no invalid rows; 1 = some invalid rows were dropped; 2 = error.
    return 1 if dropped > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
