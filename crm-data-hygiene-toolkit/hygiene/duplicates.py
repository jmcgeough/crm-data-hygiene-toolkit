"""Find records that are the same person entered more than once."""

from difflib import SequenceMatcher

import pandas as pd

from .normalize import company_match_key


class _UnionFind:
    def __init__(self, items):
        self.parent = {i: i for i in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def find_duplicates(df: pd.DataFrame, fuzzy_threshold: float = 0.92) -> pd.DataFrame:
    """Return one row per record that belongs to a duplicate group.

    Two records are linked when either:
      1. they share the same email address (after normalization), or
      2. they share the same first and last name AND their company names match
         exactly or are very similar (fuzzy ratio at or above the threshold).
    Linked records are merged into groups, so A=B and B=C puts A, B and C together.
    """
    uf = _UnionFind(df.index)
    reasons: dict[tuple, str] = {}

    # Rule 1: same email
    with_email = df[df["email"] != ""]
    for _, idx in with_email.groupby("email").groups.items():
        idx = list(idx)
        for other in idx[1:]:
            uf.union(idx[0], other)
            reasons[(idx[0], other)] = "Same email"

    # Rule 2: same name plus same or similar company
    named = df[(df["first_name"] != "") & (df["last_name"] != "")].copy()
    named["match_name"] = named["first_name"].str.lower() + "|" + named["last_name"].str.lower()
    named["match_company"] = named["company"].map(company_match_key)
    for _, block in named.groupby("match_name"):
        rows = list(block.itertuples())
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i], rows[j]
                if not a.match_company or not b.match_company:
                    continue
                score = 1.0 if a.match_company == b.match_company else _similar(a.match_company, b.match_company)
                if score >= fuzzy_threshold:
                    uf.union(a.Index, b.Index)
                    reasons.setdefault((a.Index, b.Index), "Same name and company")

    groups: dict[int, list[int]] = {}
    for idx in df.index:
        groups.setdefault(uf.find(idx), []).append(idx)
    dup_groups = [members for members in groups.values() if len(members) > 1]

    rows = []
    for group_number, members in enumerate(sorted(dup_groups, key=min), start=1):
        survivor = pick_survivor(df.loc[members])
        member_set = set(members)
        group_reasons = sorted({r for (a, b), r in reasons.items() if a in member_set and b in member_set})
        for idx in members:
            rows.append({
                "row_index": idx,
                "duplicate_group": f"DUP-{group_number:03d}",
                "match_reason": " + ".join(group_reasons),
                "is_survivor": idx == survivor,
            })
    return pd.DataFrame(rows, columns=["row_index", "duplicate_group", "match_reason", "is_survivor"])


def pick_survivor(group: pd.DataFrame) -> int:
    """Keep the most complete record. Ties go to the oldest record (the original entry)."""
    filled = (group.drop(columns=[c for c in group.columns if c.startswith("_")], errors="ignore") != "").sum(axis=1)
    created = pd.to_datetime(group.get("created_date"), errors="coerce") if "created_date" in group else None
    ranking = pd.DataFrame({"filled": filled})
    ranking["created"] = created if created is not None else pd.NaT
    ranking = ranking.sort_values(["filled", "created"], ascending=[False, True], na_position="last")
    return ranking.index[0]
