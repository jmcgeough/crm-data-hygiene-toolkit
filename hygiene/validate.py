"""Row level data quality checks. Each problem becomes one issue row a rep can act on."""

import pandas as pd

from .normalize import is_valid_email, is_valid_phone, is_valid_state

SEVERITY = {
    "Missing required field": "High",
    "Invalid email": "High",
    "Unrecognized state": "Medium",
    "Invalid phone": "Low",
    "Unknown lifecycle stage": "Medium",
}


def find_issues(df: pd.DataFrame, required_fields: list[str], valid_stages: list[str]) -> pd.DataFrame:
    issues = []

    def add(idx, field, issue, value):
        issues.append({
            "row_index": idx,
            "record_id": df.at[idx, "record_id"] if "record_id" in df else "",
            "owner": df.at[idx, "owner"] if "owner" in df else "",
            "field": field,
            "issue": issue,
            "severity": SEVERITY[issue],
            "current_value": value,
        })

    for idx, row in df.iterrows():
        for field in required_fields:
            if field in df and row[field] == "":
                add(idx, field, "Missing required field", "")
        if row.get("email") and not is_valid_email(row["email"]):
            add(idx, "email", "Invalid email", row["email"])
        if row.get("state") and not is_valid_state(row["state"]):
            add(idx, "state", "Unrecognized state", row["state"])
        if row.get("phone") and not is_valid_phone(row["phone"]):
            add(idx, "phone", "Invalid phone", row["phone"])
        if row.get("lifecycle_stage") and row["lifecycle_stage"] not in valid_stages:
            add(idx, "lifecycle_stage", "Unknown lifecycle stage", row["lifecycle_stage"])

    columns = ["row_index", "record_id", "owner", "field", "issue", "severity", "current_value"]
    return pd.DataFrame(issues, columns=columns)


def validity_counts(df: pd.DataFrame, valid_stages: list[str]) -> tuple[int, int]:
    """Return (valid values, values checked) across the fields that have a format rule."""
    checks = {
        "email": is_valid_email,
        "state": is_valid_state,
        "phone": is_valid_phone,
        "lifecycle_stage": lambda v: v in valid_stages,
    }
    valid = checked = 0
    for field, rule in checks.items():
        if field not in df:
            continue
        values = df[field][df[field] != ""]
        checked += len(values)
        valid += int(values.map(rule).sum())
    return valid, checked
