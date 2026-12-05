"""Command line entry point.

Usage:
    python clean_crm.py                               runs on the sample export
    python clean_crm.py path/to/export.csv            runs on your own export
    python clean_crm.py path/to/export.csv out_dir    choose where results go
"""

import json
import sys
from pathlib import Path

from hygiene import run, to_markdown

ROOT = Path(__file__).resolve().parent


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "sample_crm_export.csv"
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    result = run(source)

    result.cleaned.to_csv(out_dir / "cleaned_records.csv", index=False)
    result.issues.to_csv(out_dir / "issues_to_fix.csv", index=False)
    dup_detail = result.duplicates.merge(
        result.cleaned[["record_id", "first_name", "last_name", "email", "company", "owner"]],
        left_on="row_index", right_index=True,
    ) if not result.duplicates.empty else result.duplicates
    dup_detail.to_csv(out_dir / "duplicates.csv", index=False)
    result.changes.to_csv(out_dir / "auto_fixes.csv", index=False)
    (out_dir / "scorecard.json").write_text(json.dumps(result.scorecard, indent=2), encoding="utf-8")
    markdown = to_markdown(result.scorecard, source.name)
    (out_dir / "scorecard.md").write_text(markdown, encoding="utf-8")

    card = result.scorecard
    print(f"\nCRM Data Quality Score: {card['overall_score']} / 100 (Grade {card['grade']})")
    print(f"  Completeness {card['completeness_pct']}%   Validity {card['validity_pct']}%   Uniqueness {card['uniqueness_pct']}%")
    print(f"  {card['total_records']} records | {card['auto_fixed_values']} values auto fixed | "
          f"{card['records_with_issues']} records need review | {card['records_to_merge']} duplicates to merge")
    print(f"\nFull report: {out_dir / 'scorecard.md'}\n")


if __name__ == "__main__":
    main()
