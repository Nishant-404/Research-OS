"""Academic Research & Conference Information Management System (CLI).

Run:  python main.py          -> interactive menu
      python main.py --demo   -> non-interactive full demo
"""
import sys

import analytics as an
import collector
import duplicates
import regex_utils as rx
import reports
from models import SubmissionStatus
from repository import Repository
from sample_data import seed

DATA_DIR = "data"


def load_repo():
    repo = Repository.load(DATA_DIR)
    if not repo.publications:
        seed(repo)
        repo.save(DATA_DIR)
    return repo


def show(df):
    print(df.to_string() if hasattr(df, "to_string") else df)


# ------------------------- menu actions -------------------------
def list_authors(repo):
    for a in repo.authors.values():
        print(f"{a.id}  {a.name:15} {a.affiliation:18} papers={len(repo.author_index[a.id])}")


def add_author(repo):
    from models import Author
    name = input("Name: ").strip()
    email = input("Email: ").strip()
    if email and not rx.extract_emails(email):
        print("Invalid email format."); return
    aff = input("Affiliation: ").strip()
    a = Author(repo.next_id("A", repo.authors), name, email, aff)
    repo.add_author(a); print("Added", a.id)


def add_publication(repo):
    from models import Publication
    title = input("Title: ").strip()
    ids = [x.strip() for x in input("Author IDs (comma separated): ").split(",") if x.strip()]
    if any(i not in repo.authors for i in ids):
        print("Unknown author id."); return
    year = int(input("Year: "))
    area = input("Research area: ").strip()
    doi = input("DOI (optional): ").strip()
    if doi and not rx.extract_dois(doi):
        print("Invalid DOI format."); return
    venue = input("Conference ID (e.g. C001): ").strip()
    p = Publication(repo.next_id("P", repo.publications), title, ids, year, area, doi, "conference", venue)
    repo.add_publication(p); print("Added", p.id)


def submit_paper(repo):
    title = input("Paper title: ").strip()
    ids = [x.strip() for x in input("Author IDs (comma separated): ").split(",")]
    venue = input("Conference ID: ").strip()
    area = input("Area: ").strip()
    if venue not in repo.conferences or any(i not in repo.authors for i in ids):
        print("Unknown conference or author id."); return
    s = repo.submit_paper(title, ids, venue, area)
    print("Created submission", s.id)


def update_status(repo):
    list_submissions(repo)
    sid = input("Submission ID: ").strip()
    if sid not in repo.submissions:
        print("Not found."); return
    opts = list(SubmissionStatus)
    for i, st in enumerate(opts, 1): print(f"  {i}. {st.value}")
    try:
        repo.update_status(sid, opts[int(input("New status #: ")) - 1], input("Note: "))
        print("Updated.")
    except (ValueError, IndexError) as e:
        print("Error:", e)


def list_submissions(repo):
    for s in repo.submissions.values():
        print(f"{s.id}  {s.status.value:20} {repo.conferences[s.venue_id].name:8} {s.title}")


def show_history(repo):
    sid = input("Submission ID: ").strip()
    if sid in repo.submissions:
        for st, d, note in repo.submissions[sid].history: print(f"  {d}  {st:20} {note}")


def schedule(repo):
    print("\n=== CONFERENCE SCHEDULE ===")
    for c in repo.conference_schedule():
        print(f"{c.start_date} -> {c.end_date}  {c.name:8} {c.location:10} deadline: {c.submission_deadline}")


def collect_web(repo):
    q = input("Search keyword [machine learning]: ").strip() or "machine learning"
    n, label = collector.collect(repo, q, 5)
    print(f"Imported {n} records from {label}.")


def regex_demo(repo):
    text = input("Paste text: ")
    for k, v in rx.extract_all(text).items(): print(f"  {k:13}: {v}")


def dup_check(repo):
    df = duplicates.find_duplicates(repo)
    if df.empty: print("No duplicates found."); return
    show(df)
    if input("Remove second record of each pair? (y/n): ").lower() == "y":
        print("Removed", duplicates.remove_duplicates(repo, df))


def trends(repo):
    print("\n--- Papers per year (growth & 3-yr moving avg) ---"); show(an.trend_table(repo))
    print("\n--- Papers per area ---"); show(an.papers_per_area(repo))
    print("\n--- Author contributions ---"); show(an.author_contributions(repo))
    print("\n--- Conference stats ---"); show(an.conference_stats(repo))


MENU = [
    ("List authors", list_authors), ("Add author", add_author), ("Add publication", add_publication),
    ("Submit paper", submit_paper), ("List submissions", list_submissions),
    ("Update submission status", update_status), ("Submission history", show_history),
    ("Conference schedule", schedule), ("Collect from arXiv (permitted API)", collect_web),
    ("Regex extractor", regex_demo), ("Find duplicates", dup_check), ("Trend analysis", trends),
    ("Author-wise report", lambda r: reports.author_report(r)),
    ("Conference-wise report", lambda r: reports.conference_report(r)),
    ("Area-wise report", lambda r: reports.area_report(r)),
]


def menu():
    repo = load_repo()
    while True:
        print("\n===== Research Management System =====")
        for i, (name, _) in enumerate(MENU, 1): print(f"{i:2}. {name}")
        print(" 0. Save & exit")
        c = input("Choice: ").strip()
        if c == "0":
            repo.save(DATA_DIR); print("Saved. Bye."); break
        if c.isdigit() and 1 <= int(c) <= len(MENU):
            try: MENU[int(c) - 1][1](repo)
            except Exception as e: print("Error:", e)
        else:
            print("Invalid choice.")


def demo():
    repo = Repository(); seed(repo)
    schedule(repo)
    print("\n--- Submissions ---"); list_submissions(repo)
    print("\n--- Collecting ---")
    n, label = collector.collect(repo, "transformers", 5); print(f"Imported {n} from {label}")
    print("\n--- Duplicates ---"); show(duplicates.find_duplicates(repo)[["pub_1", "pub_2", "reason", "similarity"]])
    trends(repo)
    reports.author_report(repo); reports.conference_report(repo); reports.area_report(repo)


if __name__ == "__main__":
    demo() if "--demo" in sys.argv else menu()
