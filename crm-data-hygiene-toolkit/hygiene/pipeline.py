"""End to end run: load an export, standardize it, find problems, and score it."""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import normalize as n
from .duplicates import find_duplicates
from .scorecard import build_scorecard
from .validate import find_issues

DEFAULT_RULES = Path(__file__).resolve().parents[1] / "config" / "rules.json"


@dataclass
class HygieneResult:
    original: pd.DataFrame
    cleaned: pd.DataFrame
    issues: pd.DataFrame
    duplicates: pd.DataFrame
    changes: pd.DataFrame
    scorecard: dict


def load_rules(path: Path | str = DEFAULT_RULES) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def map_columns(df: pd.DataFrame, aliases: dict[str, list[str]]) -> pd.DataFrame:
    """Rename Salesforce or HubSpot headers to the standard schema. Unknown columns are kept."""
    lookup = {alias.strip().lower(): standard for standard, names in aliases.items() for alias in names + [standard]}
    renamed = {col: lookup[col.strip().lower()] for col in df.columns if col.strip().lower() in lookup}
    df = df.rename(columns=renamed)
    for standard in aliases:
        if standard not in df:
            df[standard] = ""
    return df


def standardize(df: pd.DataFrame, rules: dict) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        out[col] = out[col].map(n.clean_text)
    out["first_name"] = out["first_name"].map(n.normalize_name)
    out["last_name"] = out["last_name"].map(n.normalize_name)
    out["owner"] = out["owner"].map(n.normalize_name)
    out["email"] = out["email"].map(n.normalize_email)
    out["phone"] = out["phone"].map(n.normalize_phone)
    out["company"] = out["company"].map(n.normalize_company)
    out["website"] = out["website"].map(n.normalize_website)
    out["domain"] = out["website"].map(n.website_domain)
    out["state"] = out["state"].map(n.normalize_state)
    out["lifecycle_stage"] = out["lifecycle_stage"].map(lambda v: n.normalize_lifecycle_stage(v, rules["valid_lifecycle_stages"]))
    return out


def track_changes(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """List every value the tool fixed automatically, so the cleanup is auditable."""
    rows = []
    for col in after.columns:
        if col not in before:
            continue
        old = before[col].fillna("").astype(str)
        changed = old != after[col]
        for idx in after.index[changed]:
            rows.append({"row_index": idx, "field": col, "before": old[idx], "after": after.at[idx, col]})
    return pd.DataFrame(rows, columns=["row_index", "field", "before", "after"])


def run(path: Path | str, rules: dict | None = None) -> HygieneResult:
    rules = rules or load_rules()
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    mapped = map_columns(raw, rules["column_aliases"])
    cleaned = standardize(mapped, rules)
    changes = track_changes(mapped, cleaned)
    issues = find_issues(cleaned, rules["required_fields"], rules["valid_lifecycle_stages"])
    duplicates = find_duplicates(cleaned, rules["fuzzy_company_threshold"])

    annotated = cleaned.copy()
    issue_summary = issues.groupby("row_index")["issue"].apply(lambda s: "; ".join(sorted(set(s))))
    annotated["dq_issues"] = annotated.index.map(issue_summary).fillna("")
    dup_lookup = duplicates.set_index("row_index") if not duplicates.empty else pd.DataFrame(columns=["duplicate_group", "is_survivor"])
    annotated["duplicate_group"] = annotated.index.map(dup_lookup["duplicate_group"]).fillna("")
    annotated["keep_record"] = annotated.index.map(dup_lookup["is_survivor"]).fillna(True).astype(bool)

    scorecard = build_scorecard(annotated, issues, duplicates, changes, rules)
    return HygieneResult(mapped, annotated, issues, duplicates, changes, scorecard)
