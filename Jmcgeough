# CRM Data Hygiene Toolkit

**Turn a messy Salesforce or HubSpot export into clean, deduplicated records and a data quality scorecard your sales leaders can read in one minute.**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![pandas](https://img.shields.io/badge/pandas-data%20cleaning-150458) ![tests](https://img.shields.io/badge/tests-21%20passing-brightgreen)

## The business problem

Every CRM drifts. Reps type "Calif." in one record and "California" in the next, the same contact gets created twice by an import and a rep, and required fields get skipped. The cost shows up downstream:

* **Territory routing breaks** when the state field has ten spellings.
* **Reports double count** pipeline and contacts because of duplicates.
* **Email campaigns bounce** and hurt sender reputation because of invalid addresses.
* **Leaders stop trusting the dashboards**, and the CRM stops being the source of truth.

Most teams find out only when a quarterly report looks wrong. This toolkit makes data quality something you can measure and assign every week.

## What it does

| Step | What happens |
|---|---|
| 1. Map | Reads Salesforce or HubSpot headers (`Account Name`, `Company Name`, `MailingState`, `State/Region`...) into one standard schema. Mappings live in `config/rules.json`. |
| 2. Standardize | Auto fixes what a machine can fix safely: state names to 2 letter codes, company names without legal suffixes or ALL CAPS, phone numbers to one format, emails to lowercase, websites to one form. Every change is logged. |
| 3. Validate | Flags what needs a human: missing required fields, invalid emails, unrecognized states, bad phone numbers, lifecycle stages outside the allowed list. Each issue has a severity and an owner. |
| 4. Deduplicate | Groups records that are the same person (same email, or same name at the same or a near identical company) and picks the record to keep: the most complete one, then the oldest. |
| 5. Score | Produces a scorecard with an overall grade, three dimensions, and data quality by record owner so managers know who to coach. |

## Results on the sample export

The sample file has 120 fictional contacts with realistic data entry problems.

```
CRM Data Quality Score: 83.9 / 100 (Grade B)
  Completeness 80.0%   Validity 85.8%   Uniqueness 87.5%
  120 records | 76 values auto fixed | 40 records need review | 15 duplicates to merge
```

**Data quality by owner** (from `output/scorecard.md`)

| Owner | Records | Open issues | Clean records |
|---|---|---|---|
| (Unassigned) | 3 | 4 | 0.0% |
| Morgan Hale | 32 | 14 | 62.5% |
| Taylor Reed | 25 | 9 | 68.0% |
| Jordan Blake | 29 | 9 | 69.0% |
| Sam Ortiz | 31 | 8 | 74.2% |

In plain terms: 76 values were fixed with zero manual effort, 15 duplicate contacts can be merged, and the remaining 44 issues are split into a to do list per rep, sorted by severity.

## How the score works

Scores are measured **per record**, because a contact missing its email is not "83% complete", it simply cannot be worked.

| Dimension | Weight | Question it answers |
|---|---|---|
| Completeness | 40% | Does the record have every required field? |
| Validity | 35% | Are the values in it usable (real email format, real state, valid stage)? |
| Uniqueness | 25% | Is it the only copy of this person? |

Grades: A is 90+, B is 80+, C is 70+, D is 60+. Weights, required fields and allowed stages are all editable in `config/rules.json`.

## Output files

Running the tool writes these to `output/`:

| File | Who uses it |
|---|---|
| `scorecard.md` / `scorecard.json` | Sales or RevOps leader, weekly review or a dashboard feed |
| `issues_to_fix.csv` | Reps and admins: one row per problem, with owner and severity |
| `duplicates.csv` | CRM admin: merge groups with the record to keep marked |
| `auto_fixes.csv` | Audit trail of every value changed (before and after) |
| `cleaned_records.csv` | Standardized data, ready to re-import, with issue and duplicate flags |

## Quick start

```bash
git clone https://github.com/<your-username>/crm-data-hygiene-toolkit.git
cd crm-data-hygiene-toolkit
pip install -r requirements.txt

python clean_crm.py                                   # run on the sample data
python clean_crm.py path/to/your_export.csv           # run on your own export
python clean_crm.py path/to/your_export.csv results   # choose an output folder
```

Run the tests:

```bash
python -m pytest
```

Make a new sample file (any size):

```bash
python scripts/generate_sample_data.py data/big_sample.csv 5000
```

## Project structure

```
crm-data-hygiene-toolkit/
├── clean_crm.py               # command line entry point
├── config/rules.json          # column mappings, required fields, score weights
├── hygiene/
│   ├── normalize.py           # standardization rules (state, company, phone, email, website)
│   ├── validate.py            # issue detection with severity
│   ├── duplicates.py          # duplicate grouping and survivor selection
│   ├── scorecard.py           # scoring and the markdown report
│   └── pipeline.py            # ties the steps together
├── scripts/generate_sample_data.py
├── data/sample_crm_export.csv # fictional data only
├── tests/test_hygiene.py
└── output/                    # generated reports
```

## Design choices

* **Fix only what is safe to fix.** "Calif." becomes "CA" automatically, but "Bay Area" is flagged for a person to decide. Guessing wrong in a CRM is worse than leaving a flag.
* **Every automatic change is logged** in `auto_fixes.csv`, so an admin can review before re-importing.
* **Duplicates are never deleted.** The tool recommends which record to keep and leaves the merge to the CRM, where activity history and related deals move with it.
* **Config over code.** A RevOps admin can change required fields or scoring weights without touching Python.

## Ideas for what's next

* Pull data directly from the Salesforce or HubSpot API on a schedule
* Push the weekly score to Slack and track the trend over time
* Add account level checks (parent and child accounts, industry, employee count)
* A Streamlit dashboard for non technical users to upload a file and download results

## About

Built by **Jake McGeough**, a GTM and sales operations professional with 9+ years across pharma, biotech and insurance. I implemented HubSpot from scratch at an early stage diagnostics company and work in Salesforce every day; this toolkit packages the cleanup work I've done by hand into something repeatable.

[LinkedIn](https://linkedin.com/in/jacob-mcgeough)

*All names, companies and contact details in this repo are fictional.*
