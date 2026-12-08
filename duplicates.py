"""Layered duplicate detection: DOI -> normalised title -> fuzzy title."""
import re
from difflib import SequenceMatcher
from itertools import combinations

import pandas as pd


def normalise(title: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", title.lower())).strip()


def find_duplicates(repo, threshold=0.88):
    rows = []
    for p1, p2 in combinations(repo.publications.values(), 2):
        reason, score = None, 0.0
        if p1.doi and p2.doi and p1.doi.lower() == p2.doi.lower():
            reason, score = "Same DOI", 1.0
        else:
            n1, n2 = normalise(p1.title), normalise(p2.title)
            if n1 == n2:
                reason, score = "Same normalised title", 1.0
            else:
                score = SequenceMatcher(None, n1, n2).ratio()
                shared = set(p1.author_ids) & set(p2.author_ids)
                if score >= threshold and shared and abs(p1.year - p2.year) <= 1:
                    reason = "Fuzzy title + shared author"
        if reason:
            rows.append({"pub_1": p1.id, "pub_2": p2.id, "title_1": p1.title,
                         "title_2": p2.title, "reason": reason, "similarity": round(score, 2)})
    return pd.DataFrame(rows, columns=["pub_1", "pub_2", "title_1", "title_2",
                                       "reason", "similarity"])


def remove_duplicates(repo, dup_df):
    """Keep the first record of each pair, delete the second. Returns count removed."""
    removed = 0
    for _, row in dup_df.iterrows():
        pid = row["pub_2"]
        if pid in repo.publications:
            p = repo.publications.pop(pid)
            for aid in p.author_ids:
                repo.author_index[aid].discard(pid)
            removed += 1
    return removed
