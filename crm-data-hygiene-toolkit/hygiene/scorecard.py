"""Turn the findings into a scorecard a sales leader can read in one minute."""

import pandas as pd


def grade(score: float) -> str:
    for cutoff, letter in [(90, "A"), (80, "B"), (70, "C"), (60, "D")]:
        if score >= cutoff:
            return letter
    return "F"


def build_scorecard(cleaned: pd.DataFrame, issues: pd.DataFrame, duplicates: pd.DataFrame,
                    changes: pd.DataFrame, rules: dict) -> dict:
    total = len(cleaned)
    required = [f for f in rules["required_fields"] if f in cleaned]

    # Scores are record level: a contact missing its email is not "83% complete", it cannot be worked.
    complete_records = int((cleaned[required] != "").all(axis=1).sum()) if required else total
    completeness = 100 * complete_records / total if total else 100.0

    format_issues = issues[issues["issue"] != "Missing required field"] if not issues.empty else issues
    invalid_records = format_issues["row_index"].nunique() if not format_issues.empty else 0
    validity = 100 * (total - invalid_records) / total if total else 100.0

    extra_copies = int((~duplicates["is_survivor"]).sum()) if not duplicates.empty else 0
    uniqueness = 100 * (total - extra_copies) / total if total else 100.0

    w = rules["score_weights"]
    overall = completeness * w["completeness"] + validity * w["validity"] + uniqueness * w["uniqueness"]

    field_fill = {f: round(100 * (cleaned[f] != "").mean(), 1) for f in required}

    issue_counts = (issues.groupby(["issue", "severity"]).size().reset_index(name="count")
                    .sort_values("count", ascending=False).to_dict("records")) if not issues.empty else []

    fixes = changes.groupby("field").size().sort_values(ascending=False).to_dict() if not changes.empty else {}

    records_with_issues = set(issues["row_index"]) if not issues.empty else set()
    by_owner = []
    owners = cleaned["owner"].replace("", "(Unassigned)")
    for owner, idx in owners.groupby(owners).groups.items():
        n_records = len(idx)
        n_issues = int(issues["row_index"].isin(idx).sum()) if not issues.empty else 0
        clean_records = sum(1 for i in idx if i not in records_with_issues)
        by_owner.append({
            "owner": owner,
            "records": n_records,
            "issues": n_issues,
            "clean_record_pct": round(100 * clean_records / n_records, 1),
        })
    by_owner.sort(key=lambda r: r["clean_record_pct"])

    return {
        "total_records": total,
        "overall_score": round(overall, 1),
        "grade": grade(overall),
        "completeness_pct": round(completeness, 1),
        "validity_pct": round(validity, 1),
        "uniqueness_pct": round(uniqueness, 1),
        "records_with_issues": len(records_with_issues),
        "clean_record_pct": round(100 * (total - len(records_with_issues)) / total, 1) if total else 100.0,
        "total_issues": len(issues),
        "duplicate_groups": int(duplicates["duplicate_group"].nunique()) if not duplicates.empty else 0,
        "records_to_merge": extra_copies,
        "auto_fixed_values": int(len(changes)),
        "auto_fixed_by_field": fixes,
        "field_fill_rate_pct": field_fill,
        "issues_by_type": issue_counts,
        "by_owner": by_owner,
    }


def to_markdown(card: dict, source_name: str = "") -> str:
    lines = [
        "# CRM Data Quality Scorecard",
        "",
        f"Source: `{source_name}`" if source_name else "",
        "",
        f"## Overall: {card['overall_score']} / 100 (Grade {card['grade']})",
        "",
        "| Dimension | Score | What it measures |",
        "|---|---|---|",
        f"| Completeness | {card['completeness_pct']}% | Records with every required field filled in |",
        f"| Validity | {card['validity_pct']}% | Records whose emails, states, phones and stages are all usable |",
        f"| Uniqueness | {card['uniqueness_pct']}% | Records that are not extra copies of someone else |",
        "",
        "## Summary",
        "",
        f"* **{card['total_records']}** records reviewed",
        f"* **{card['auto_fixed_values']}** values standardized automatically",
        f"* **{card['clean_record_pct']}%** of records are fully clean after auto fixes",
        f"* **{card['records_with_issues']}** records still need a human fix ({card['total_issues']} issues)",
        f"* **{card['duplicate_groups']}** duplicate groups found, **{card['records_to_merge']}** records to merge",
        "",
        "## Issues to fix",
        "",
        "| Issue | Severity | Count |",
        "|---|---|---|",
    ]
    lines += [f"| {r['issue']} | {r['severity']} | {r['count']} |" for r in card["issues_by_type"]]
    lines += ["", "## Values fixed automatically", "", "| Field | Values fixed |", "|---|---|"]
    lines += [f"| {field} | {count} |" for field, count in card["auto_fixed_by_field"].items()]
    lines += ["", "## Fill rate for required fields", "", "| Field | Filled |", "|---|---|"]
    lines += [f"| {field} | {pct}% |" for field, pct in card["field_fill_rate_pct"].items()]
    lines += ["", "## Data quality by owner", "", "| Owner | Records | Open issues | Clean records |", "|---|---|---|---|"]
    lines += [f"| {r['owner']} | {r['records']} | {r['issues']} | {r['clean_record_pct']}% |" for r in card["by_owner"]]
    return "\n".join(line for line in lines if line is not None) + "\n"
