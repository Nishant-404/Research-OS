"""Seed data (includes deliberate duplicates for the demo)."""
from .models import Author, Conference, Journal, Publication, SubmissionStatus


def seed(repo):
    names = [("Anil Rao", "anil@iisc.ac.in", "IISc"), ("Meera Nair", "meera@iitm.ac.in", "IIT Madras"),
             ("Sara Khan", "sara@example.org", "IIIT Hyderabad"), ("Dev Patel", "dev@example.org", "IIT Bombay"),
             ("Priya Menon", "priya@pu.edu", "Presidency Univ"), ("Rahul Das", "rahul@pu.edu", "Presidency Univ"),
             ("Kavya Iyer", "kavya@iitd.ac.in", "IIT Delhi"), ("Arjun Singh", "arjun@nitk.edu.in", "NITK")]
    for i, (n, e, aff) in enumerate(names, 1):
        repo.add_author(Author(f"A{i:03d}", n, e, aff, "", []))

    repo.add_journal(Journal("J001", "Journal of Machine Learning Research", "JMLR Inc", "1532-4435"))
    repo.add_journal(Journal("J002", "IEEE Transactions on Information Forensics", "IEEE", "1556-6013"))

    for cid, n, loc, s, e, d in [
        ("C001", "NeurIPS", "Vancouver", "2026-12-08", "2026-12-14", "2026-05-15"),
        ("C002", "ACL", "Bangkok", "2026-08-02", "2026-08-07", "2026-02-20"),
        ("C003", "ICDM", "Mumbai", "2027-01-18", "2027-01-21", "2026-09-10")]:
        repo.add_conference(Conference(cid, n, loc, s, e, d))

    P = Publication
    pubs = [
        ("Efficient Transformers for Text", ["A001", "A002"], 2021, "NLP", "10.1000/nlp.001", "C002"),
        ("Graph Networks for IoT Security", ["A003", "A001"], 2022, "Security", "10.1000/sec.002", "C003"),
        ("A Survey of Retrieval Augmented Generation", ["A004"], 2022, "Information Retrieval", "10.1000/ir.003", "C001"),
        ("Self-Supervised Vision Models", ["A005", "A006"], 2023, "Computer Vision", "10.1000/cv.004", "C001"),
        ("Federated Learning at the Edge", ["A002", "A007"], 2023, "Machine Learning", "10.1000/ml.005", "C001"),
        ("Low-Resource Machine Translation", ["A001", "A008"], 2023, "NLP", "10.1000/nlp.006", "C002"),
        ("Intrusion Detection Using Deep Learning", ["A003"], 2024, "Security", "10.1000/sec.007", "C003"),
        ("Neural Ranking for Search", ["A004", "A007"], 2024, "Information Retrieval", "10.1000/ir.008", "C003"),
        ("Diffusion Models for Medical Imaging", ["A005"], 2024, "Computer Vision", "10.1000/cv.009", "C001"),
        ("Prompt Tuning for Small Language Models", ["A001", "A006"], 2025, "NLP", "10.1000/nlp.010", "C002"),
        ("Explainable AI in Healthcare", ["A007", "A008"], 2025, "AI", "10.1000/ai.011", "C001"),
        ("Scalable Graph Learning", ["A002", "A004"], 2025, "Machine Learning", "10.1000/ml.012", "C003"),
        # ---- deliberate duplicates ----
        ("EFFICIENT TRANSFORMERS FOR TEXT!", ["A001", "A002"], 2021, "NLP", "", "C002"),          # normalised title
        ("Graph Networks for IoT Security", ["A003", "A001"], 2022, "Security", "10.1000/SEC.002", "C003"),  # DOI (case)
        ("Federated Learning at the Edge.", ["A002", "A007"], 2024, "Machine Learning", "", "C001"),  # fuzzy
    ]
    for i, (t, au, y, ar, doi, v) in enumerate(pubs, 1):
        repo.add_publication(P(f"P{i:03d}", t, au, y, ar, doi, "conference", v))

    s1 = repo.submit_paper("Quantised LLMs on Edge Devices", ["A001", "A005"], "C001", "Machine Learning", "2026-04-01")
    s2 = repo.submit_paper("Phishing Detection with Transformers", ["A003"], "C003", "Security", "2026-05-12")
    s3 = repo.submit_paper("Legal Document Retrieval", ["A004", "A008"], "C002", "Information Retrieval", "2026-01-30")
    s4 = repo.submit_paper("Multilingual Sentiment Analysis", ["A002"], "C002", "NLP", "2026-02-10")
    repo.update_status(s1.id, SubmissionStatus.UNDER_REVIEW, "Assigned 3 reviewers", "2026-04-10")
    repo.update_status(s1.id, SubmissionStatus.ACCEPTED, "Accepted as poster", "2026-06-01")
    repo.update_status(s3.id, SubmissionStatus.UNDER_REVIEW, "", "2026-02-05")
    repo.update_status(s3.id, SubmissionStatus.REJECTED, "Out of scope", "2026-03-15")
    repo.update_status(s4.id, SubmissionStatus.UNDER_REVIEW, "", "2026-02-20")
    repo.update_status(s4.id, SubmissionStatus.REVISION, "Needs more baselines", "2026-03-20")
