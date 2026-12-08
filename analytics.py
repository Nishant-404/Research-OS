"""Pandas + NumPy analytics."""
import numpy as np
import pandas as pd


def publications_df(repo):
    return pd.DataFrame([{
        "id": p.id, "title": p.title, "year": p.year, "area": p.area,
        "venue_type": p.venue_type, "venue_id": p.venue_id,
        "n_authors": len(p.author_ids), "doi": p.doi,
    } for p in repo.publications.values()])


def author_pub_df(repo):
    """One row per (author, publication) -- 'exploded' view."""
    rows = []
    for p in repo.publications.values():
        for aid in p.author_ids:
            rows.append({"author_id": aid, "author": repo.authors[aid].name,
                         "pub_id": p.id, "year": p.year, "area": p.area,
                         "venue_id": p.venue_id})
    return pd.DataFrame(rows)


def papers_per_year(repo):
    df = publications_df(repo)
    return df[df.year > 0].groupby("year").size().rename("papers")


def growth_rate(series):
    """Year-over-year % growth using NumPy."""
    v = series.to_numpy(dtype=float)
    g = np.full(len(v), np.nan)
    g[1:] = np.where(v[:-1] != 0, (v[1:] - v[:-1]) / v[:-1] * 100, np.nan)
    return pd.Series(np.round(g, 1), index=series.index, name="growth_%")


def moving_average(series, window=3):
    v = series.to_numpy(dtype=float)
    if len(v) < window:
        return pd.Series(v, index=series.index, name="moving_avg")
    ma = np.convolve(v, np.ones(window) / window, mode="valid")
    out = np.concatenate([np.full(window - 1, np.nan), ma])
    return pd.Series(np.round(out, 2), index=series.index, name="moving_avg")


def trend_table(repo):
    s = papers_per_year(repo)
    return pd.concat([s, growth_rate(s), moving_average(s)], axis=1)


def papers_per_area(repo):
    return publications_df(repo).groupby("area").size().sort_values(ascending=False).rename("papers")


def area_year_pivot(repo):
    df = publications_df(repo)
    return df.pivot_table(index="area", columns="year", values="id",
                          aggfunc="count", fill_value=0)


def author_contributions(repo):
    df = author_pub_df(repo)
    out = df.groupby(["author_id", "author"]).size().rename("papers").reset_index()
    total = out["papers"].sum()
    out["contribution_%"] = np.round(out["papers"] / total * 100, 1)
    return out.sort_values("papers", ascending=False).reset_index(drop=True)


def conference_stats(repo):
    df = publications_df(repo)
    pubs = (df[df.venue_type == "conference"].groupby("venue_id")
            .agg(papers=("id", "count"), avg_authors=("n_authors", "mean")).round(2))
    subs = pd.DataFrame([{"venue_id": s.venue_id, "status": s.status.value}
                         for s in repo.submissions.values()])
    if not subs.empty:
        counts = pd.crosstab(subs.venue_id, subs.status)
        total = counts.sum(axis=1)
        acc = counts["Accepted"] if "Accepted" in counts else 0
        counts["acceptance_rate_%"] = np.round(np.asarray(acc) / total.to_numpy() * 100, 1)
        pubs = pubs.join(counts, how="outer")
    pubs.index = [repo.conferences[i].name if i in repo.conferences else i for i in pubs.index]
    return pubs.fillna(0)
