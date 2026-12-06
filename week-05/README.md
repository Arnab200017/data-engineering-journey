# Module 5: Robust Sales Data Pipeline

## Level 1: Robust Report
Implemented a robust CSV data validation pipeline using custom exceptions, logging, and rejected-record reporting.

## Level 2: ETL Classes
Implemented an object-oriented ETL pipeline using abstract classes, inheritance, and composition. The pipeline extracts, transforms, validates, and loads sales records.

## Level 3: Retry Mechanism
Implemented a FlakyCsvExtractor and RetryingExtractor with exponential backoff to handle temporary extraction failures. Added JsonLoader to save clean records in JSON format.

## Results
- Total records: 30
- Clean records: 22
- Cancelled records: 2
- Rejected records: 8
- Sales amount: Tk 19,564.25
- Failure rate: 26.7%