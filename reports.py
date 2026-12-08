"""Author-wise, conference-wise and research-area-wise reports (print + CSV)."""
import os

import pandas as pd

import analytics as an


def _export(df, name, folder="reports"):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    df.to_csv(path)
    return path


def author_report(repo, export=True):
    df = an.author_pub_df(repo)
    rep = (df.groupby(["author_id", "author"])
           .agg(papers=("pub_id", "count"), first_year=("year", "min"),
                last_year=("year", "max"), areas=("area", lambda s: ", ".join(sorted(set(s)))))
           .reset_index().sort_values("papers", ascending=False))
    rep["coauthors"] = rep["author_id"].map(
        lambda aid: len({a for pid in repo.author_index[aid]
                         for a in repo.publications[pid].author_ids} - {aid}))
    print("\n=== AUTHOR-WISE REPORT ===")
    print(rep.to_string(index=False))
    if export: print("Saved:", _export(rep, "author_report.csv"))
    return rep


def conference_report(repo, export=True):
    rep = an.conference_stats(repo)
    print("\n=== CONFERENCE-WISE REPORT ===")
    print(rep.to_string())
    if export: print("Saved:", _export(rep, "conference_report.csv"))
    return rep


def area_report(repo, export=True):
    pivot = an.area_year_pivot(repo)
    pivot["total"] = pivot.sum(axis=1)
    pivot = pivot.sort_values("total", ascending=False)
    print("\n=== RESEARCH-AREA-WISE REPORT (papers per year) ===")
    print(pivot.to_string())
    if export: print("Saved:", _export(pivot, "area_report.csv"))
    return pivot
