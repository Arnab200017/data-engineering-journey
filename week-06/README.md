# Week 06 - ThelaGari Sales Reporting CLI

## Project Description

This project reads a sales CSV file, validates records, skips invalid rows, and generates a sales report.

It can rank sales by revenue or quantity and group results by item, customer, or payment method.

The report supports table, JSON, and CSV formats.

## Requirements

- Python 3
- python-dotenv
- PyYAML

## Fresh Clone and Installation

Clone my GitHub repository:

```powershell
git clone https://github.com/Arnab200017/data-engineering-journey.git
cd data-engineering-journey
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Create the local environment file:

```powershell
Copy-Item week-06/.env.example week-06/.env
```

The `.env` file contains local environment configuration and must not be committed to Git.

## Run the Report

Run the default report:

```powershell
python week-06/report.py
```

Show available options:

```powershell
python week-06/report.py --help
```

Rank by quantity:

```powershell
python week-06/report.py --by quantity --top 3
```

Group by payment method:

```powershell
python week-06/report.py --group payment
```

Include cancelled orders:

```powershell
python week-06/report.py --include-cancelled --group payment --top 1
```

## Configuration Priority

The program reads settings from four sources.

Priority from lowest to highest:

1. Python defaults
2. config.yaml
3. Environment variables
4. Command-line arguments

A higher-priority source overrides a lower-priority source.

### Configuration Precedence Tests

**Test 1: Command-line argument overrides YAML**

```powershell
python week-06/report.py --log-level DEBUG --top 2
```

Expected debug output:

```text
top = 2 (from command line)
```

**Test 2: Environment variable overrides YAML**

```powershell
$env:REPORT_TOP="3"
python week-06/report.py --log-level DEBUG
Remove-Item Env:REPORT_TOP
```

Expected debug output:

```text
top = 3 (from env (REPORT_TOP))
```

**Test 3: Command-line argument overrides environment variable**

```powershell
$env:REPORT_TOP="3"
python week-06/report.py --log-level DEBUG --top 2
Remove-Item Env:REPORT_TOP
```

Expected debug output:

```text
top = 2 (from command line)
```

## Report Output Formats

### JSON format

```powershell
python week-06/report.py --format json --top 2
```

### CSV format

```powershell
python week-06/report.py --format csv --top 5
```

### Save report to a file

```powershell
python week-06/report.py --format csv --out week-06/top_items.csv
```

The report is saved to the specified file. A human-readable summary is still displayed on the screen.

## API Key

The API key is loaded from the `.env` file using python-dotenv.

The `.env` file is ignored by Git to protect secrets.

The `.env.example` file is provided as a template.

The program displays only a masked API key, never the complete key.

## Invalid Records

The program detects invalid records, logs the reason, and skips them.

Examples include:

- Invalid quantity
- Empty order ID
- Invalid date
- Invalid amount
- Missing CSV fields

## Exit Codes

- `0` = Success: No invalid rows were found.
- `1` = Partial success: Report generated, but some rows were dropped.
- `2` = Error: Invalid settings, invalid arguments, or file/output error.

## Hard-Coded Setting

The API key environment variable name, `THELAGARI_API_KEY`, is fixed in the program. It is kept as a standard environment variable name so that the program can load the secret consistently without exposing the actual secret value in the source code.

## Git Status Screenshot

Before submitting, check the Git status:

```powershell
git status
```

Take a screenshot showing the modified and untracked assignment files. Make sure the `.env` file and its actual secret value are not included.

## GitHub Repository

Repository: https://github.com/Arnab200017/data-engineering-journey
