from pathlib import Path

import pandas as pd
import pytest

from hygiene import normalize as n
from hygiene import run
from hygiene.duplicates import find_duplicates

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("raw, expected", [
    ("California", "CA"), ("calif.", "CA"), ("ca", "CA"), (" N.Y. ", "NY"),
    ("Mass.", "MA"), ("north carolina", "NC"), ("Bay Area", "Bay Area"), ("", ""),
])
def test_normalize_state(raw, expected):
    assert n.normalize_state(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("Northwind Bio, Inc.", "Northwind Bio"), ("NORTHWIND BIO LLC", "Northwind Bio"),
    ("northwind bio corp.", "Northwind Bio"), ("Harbor Light Analytics", "Harbor Light Analytics"),
])
def test_normalize_company(raw, expected):
    assert n.normalize_company(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("5105551234", "(510) 555-1234"), ("+1 510.555.1234", "(510) 555-1234"),
    ("510-555-1234", "(510) 555-1234"), ("n/a", ""), ("5551234", "5551234"),
])
def test_normalize_phone(raw, expected):
    assert n.normalize_phone(raw) == expected


def test_email_rules():
    assert n.normalize_email("  Ava.Kim@Example.COM ") == "ava.kim@example.com"
    assert n.is_valid_email("ava.kim@northwind.example")
    for bad in ["ava.kim@", "ava.kim at northwind.example", "ava@@northwind.example", "ava@northwind"]:
        assert not n.is_valid_email(n.normalize_email(bad))


def test_website():
    assert n.normalize_website("WWW.Northwind.example/") == "https://www.northwind.example"
    assert n.website_domain("https://www.northwind.example/about") == "northwind.example"


def test_duplicates_by_email_and_by_name_company():
    df = pd.DataFrame([
        {"first_name": "Ava", "last_name": "Kim", "email": "ava@n.example", "company": "Northwind Bio", "created_date": "2025-01-01"},
        {"first_name": "Ava", "last_name": "Kim", "email": "ava@n.example", "company": "Northwind Bio", "created_date": "2025-03-01"},
        {"first_name": "Liam", "last_name": "Chen", "email": "", "company": "Harbor Light", "created_date": "2025-02-01"},
        {"first_name": "Liam", "last_name": "Chen", "email": "liam@h.example", "company": "Harbor Light LLC", "created_date": "2025-04-01"},
        {"first_name": "Zoe", "last_name": "Ward", "email": "zoe@s.example", "company": "Summit", "created_date": "2025-01-01"},
    ])
    dups = find_duplicates(df)
    assert dups["duplicate_group"].nunique() == 2
    assert 4 not in set(dups["row_index"])
    survivors = set(dups[dups["is_survivor"]]["row_index"])
    assert 0 in survivors          # tie on completeness, oldest wins
    assert 3 in survivors          # the copy with an email wins


def test_full_run_on_sample():
    result = run(ROOT / "data" / "sample_crm_export.csv")
    card = result.scorecard
    assert card["total_records"] == 120
    assert 0 <= card["overall_score"] <= 100
    assert card["duplicate_groups"] > 0
    assert set(result.cleaned["state"]) - {""} - n.VALID_CODES <= {"Bay Area", "Cali", "NYC", "Boston"}
