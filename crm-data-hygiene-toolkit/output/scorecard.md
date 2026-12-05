# CRM Data Quality Scorecard

Source: `sample_crm_export.csv`

## Overall: 83.9 / 100 (Grade B)

| Dimension | Score | What it measures |
|---|---|---|
| Completeness | 80.0% | Records with every required field filled in |
| Validity | 85.8% | Records whose emails, states, phones and stages are all usable |
| Uniqueness | 87.5% | Records that are not extra copies of someone else |

## Summary

* **120** records reviewed
* **76** values standardized automatically
* **66.7%** of records are fully clean after auto fixes
* **40** records still need a human fix (44 issues)
* **15** duplicate groups found, **15** records to merge

## Issues to fix

| Issue | Severity | Count |
|---|---|---|
| Missing required field | High | 26 |
| Invalid phone | Low | 8 |
| Invalid email | High | 6 |
| Unknown lifecycle stage | Medium | 2 |
| Unrecognized state | Medium | 2 |

## Values fixed automatically

| Field | Values fixed |
|---|---|
| state | 18 |
| company | 15 |
| email | 12 |
| phone | 12 |
| website | 10 |
| first_name | 7 |
| lifecycle_stage | 2 |

## Fill rate for required fields

| Field | Filled |
|---|---|
| first_name | 100.0% |
| last_name | 95.0% |
| email | 90.8% |
| company | 97.5% |
| state | 97.5% |
| owner | 97.5% |

## Data quality by owner

| Owner | Records | Open issues | Clean records |
|---|---|---|---|
| (Unassigned) | 3 | 4 | 0.0% |
| Morgan Hale | 32 | 14 | 62.5% |
| Taylor Reed | 25 | 9 | 68.0% |
| Jordan Blake | 29 | 9 | 69.0% |
| Sam Ortiz | 31 | 8 | 74.2% |
