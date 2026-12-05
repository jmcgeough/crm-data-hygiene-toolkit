"""Generate a messy, HubSpot style contact export for demos and tests.

All people and companies are fictional. Domains use the reserved .example TLD.
The same seed always produces the same file, so results in the README are reproducible.

Usage:
    python scripts/generate_sample_data.py              writes data/sample_crm_export.csv
    python scripts/generate_sample_data.py out.csv 500  custom path and row count
"""

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

SEED = 42

FIRST_NAMES = [
    "Ava", "Liam", "Maya", "Noah", "Priya", "Ethan", "Sofia", "Lucas", "Chloe", "Mateo",
    "Grace", "Owen", "Hannah", "Diego", "Zoe", "Caleb", "Nina", "Ryan", "Leah", "Marcus",
]
LAST_NAMES = [
    "Nguyen", "Patel", "Garcia", "Kim", "Johnson", "Rossi", "Okafor", "Chen", "Silva", "Murphy",
    "Schmidt", "Lopez", "Hughes", "Ward", "Bennett", "Ito", "Khan", "Foster", "Reyes", "Price",
]
COMPANIES = [
    ("Northwind Bio", "northwindbio.example"),
    ("Harbor Light Analytics", "harborlight.example"),
    ("Summit Ridge Health", "summitridge.example"),
    ("Bluefin Diagnostics", "bluefindx.example"),
    ("Cedar Grove Insurance", "cedargrove.example"),
    ("Pacific Crest Labs", "pacificcrest.example"),
    ("Granite Peak Software", "granitepeak.example"),
    ("Silverline Benefits", "silverline.example"),
    ("Redwood Therapeutics", "redwoodtx.example"),
    ("Lakeshore Logistics", "lakeshore.example"),
    ("Orchard Valley Foods", "orchardvalley.example"),
    ("Brightpath Learning", "brightpath.example"),
]
STATES = ["CA", "NY", "TX", "MA", "WA", "CT", "IL", "CO", "NC", "FL"]
STATE_MESS = {
    "CA": ["California", "calif.", "ca", "Calif", "Cali", "Bay Area"],
    "NY": ["New York", "N.Y.", "ny", "NYC"],
    "TX": ["Texas", "tx", "Tex."],
    "MA": ["Massachusetts", "Mass.", "ma", "Boston"],
    "WA": ["Washington", "wa"],
    "CT": ["Connecticut", "Conn.", "ct"],
    "IL": ["Illinois", "il"],
    "CO": ["Colorado", "co"],
    "NC": ["North Carolina", "nc"],
    "FL": ["Florida", "Fla.", "fl"],
}
COMPANY_SUFFIX_MESS = [", Inc.", " Inc", " LLC", " Corp.", " Co.", ""]
OWNERS = ["Jordan Blake", "Sam Ortiz", "Taylor Reed", "Morgan Hale"]
STAGES = ["Subscriber", "Lead", "MQL", "SQL", "Opportunity", "Customer"]
BAD_STAGES = ["mql", "Prospect", "Hot!!", "sales qualified"]

HEADERS = [
    "Record ID", "First Name", "Last Name", "Email", "Phone Number", "Company Name",
    "Website", "State/Region", "Contact Owner", "Lifecycle Stage", "Create Date",
]


def clean_record(rng: random.Random, record_id: int) -> dict:
    first = rng.choice(FIRST_NAMES)
    last = rng.choice(LAST_NAMES)
    company, domain = rng.choice(COMPANIES)
    created = date(2025, 1, 1) + timedelta(days=rng.randint(0, 690))
    return {
        "Record ID": str(100000 + record_id),
        "First Name": first,
        "Last Name": last,
        "Email": f"{first.lower()}.{last.lower()}@{domain}",
        "Phone Number": f"({rng.randint(201, 989)}) {rng.randint(200, 999)}-{rng.randint(1000, 9999)}",
        "Company Name": company,
        "Website": f"https://www.{domain}",
        "State/Region": rng.choice(STATES),
        "Contact Owner": rng.choice(OWNERS),
        "Lifecycle Stage": rng.choice(STAGES),
        "Create Date": created.isoformat(),
    }


def make_messy(rng: random.Random, row: dict) -> dict:
    """Apply one or two realistic data entry problems to a clean row."""
    row = dict(row)
    for _ in range(rng.choice([1, 1, 2])):
        problem = rng.choice([
            "state", "state", "company_suffix", "company_case", "phone_format",
            "missing", "missing", "bad_email", "whitespace", "bad_stage", "website_format",
        ])
        if problem == "state":
            row["State/Region"] = rng.choice(STATE_MESS.get(row["State/Region"], [row["State/Region"]]))
        elif problem == "company_suffix":
            row["Company Name"] = row["Company Name"] + rng.choice(COMPANY_SUFFIX_MESS)
        elif problem == "company_case":
            row["Company Name"] = rng.choice([row["Company Name"].upper(), row["Company Name"].lower()])
        elif problem == "phone_format":
            digits = "".join(c for c in row["Phone Number"] if c.isdigit())
            row["Phone Number"] = rng.choice([
                digits, f"+1 {digits[:3]}.{digits[3:6]}.{digits[6:]}", f"{digits[:3]}-{digits[3:6]}-{digits[6:]}", "n/a",
                digits[:7], f"{digits[:3]}-{digits[3:6]}-{digits[6:]} ext 12",
            ])
        elif problem == "missing":
            field = rng.choice(["Email", "Company Name", "State/Region", "Contact Owner", "Phone Number", "Last Name", "Email"])
            row[field] = ""
        elif problem == "bad_email" and row["Email"]:
            local, _, domain = row["Email"].partition("@")
            row["Email"] = rng.choice([f"{local}@", f"{local} at {domain}", f"{local}@@{domain}", f"{local}@{domain.split('.')[0]}"])
        elif problem == "whitespace":
            row["First Name"] = f"  {row['First Name']} "
            row["Email"] = row["Email"].upper() if row["Email"] else row["Email"]
        elif problem == "bad_stage":
            row["Lifecycle Stage"] = rng.choice(BAD_STAGES)
        elif problem == "website_format":
            row["Website"] = rng.choice([row["Website"].replace("https://www.", ""), row["Website"] + "/", row["Website"].upper()])
    return row


def make_duplicate(rng: random.Random, original: dict, record_id: int) -> dict:
    """Same person entered again, usually by a different rep or an import."""
    dup = dict(original)
    dup["Record ID"] = str(100000 + record_id)
    dup["Contact Owner"] = rng.choice(OWNERS)
    variant = rng.choice(["exact", "email_case", "company_variant", "missing_email"])
    if variant == "email_case":
        dup["Email"] = dup["Email"].upper()
    elif variant == "company_variant":
        dup["Company Name"] = dup["Company Name"] + rng.choice([", Inc.", " LLC"])
        dup["State/Region"] = rng.choice(STATE_MESS.get(dup["State/Region"], [dup["State/Region"]]))
    elif variant == "missing_email":
        dup["Email"] = ""
    return dup


def generate(rows: int = 120, seed: int = SEED) -> list[dict]:
    rng = random.Random(seed)
    records: list[dict] = []
    next_id = 1
    while len(records) < rows:
        row = clean_record(rng, next_id)
        next_id += 1
        if rng.random() < 0.6:
            row = make_messy(rng, row)
        records.append(row)
        if rng.random() < 0.15 and len(records) < rows:
            records.append(make_duplicate(rng, row, next_id))
            next_id += 1
    rng.shuffle(records)
    return records


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "data" / "sample_crm_export.csv"
    rows = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(generate(rows))
    print(f"Wrote {rows} rows to {out}")


if __name__ == "__main__":
    main()
