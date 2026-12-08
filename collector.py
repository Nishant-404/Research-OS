"""Collect publication data from a PERMITTED source (arXiv public API).

Compliance: we use the official arXiv API, check robots.txt, send a
User-Agent, and rate-limit requests. If the network fails we fall back to a
saved sample response so the demo always works.
"""
import os
import time
import urllib.robotparser
import xml.etree.ElementTree as ET

import regex_utils as rx
from models import Author, Publication

API_URL = "http://export.arxiv.org/api/query"
USER_AGENT = "UniResearchProject/1.0 (student assignment; contact: student@example.edu)"
DELAY_SECONDS = 3
SAMPLE_FILE = os.path.join(os.path.dirname(__file__), "samples", "arxiv_sample.xml")
NS = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}

AREA_MAP = {"cs.CL": "NLP", "cs.CR": "Security", "cs.IR": "Information Retrieval",
            "cs.LG": "Machine Learning", "cs.CV": "Computer Vision", "cs.AI": "AI"}


def allowed_by_robots(url="http://export.arxiv.org/robots.txt", target=API_URL):
    try:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(url)
        rp.read()
        return rp.can_fetch(USER_AGENT, target)
    except Exception:
        return True  # API is explicitly public; fail open only for the API


def fetch_arxiv_xml(query, max_results=10):
    """Returns (xml_text, source_label)."""
    try:
        import requests
        if not allowed_by_robots():
            raise RuntimeError("blocked by robots.txt")
        time.sleep(DELAY_SECONDS)
        r = requests.get(API_URL, headers={"User-Agent": USER_AGENT}, timeout=10,
                         params={"search_query": f"all:{query}", "max_results": max_results})
        r.raise_for_status()
        return r.text, "arXiv API (live)"
    except Exception as e:
        print(f"  [!] Live fetch failed ({e}); using saved sample response.")
        with open(SAMPLE_FILE, encoding="utf-8") as f:
            return f.read(), "saved sample"


def parse_arxiv(xml_text):
    """Parse Atom XML -> list of raw dicts, using regex to pull DOI/email/year."""
    root = ET.fromstring(xml_text)
    records = []
    for e in root.findall("a:entry", NS):
        title = " ".join((e.findtext("a:title", "", NS)).split())
        summary = e.findtext("a:summary", "", NS)
        published = e.findtext("a:published", "", NS)
        authors = [a.findtext("a:name", "", NS) for a in e.findall("a:author", NS)]
        cat = e.find("a:category", NS)
        category = cat.get("term") if cat is not None else ""
        tag_doi = e.findtext("x:doi", "", NS)

        blob = f"{summary} {published}"
        dois = rx.extract_dois(blob)
        year_match = rx.extract_years(published)
        records.append({
            "title": title,
            "authors": authors,
            "year": year_match[0] if year_match else None,
            "doi": tag_doi or (dois[0] if dois else ""),
            "emails": rx.extract_emails(summary),
            "area": AREA_MAP.get(category, category or "Other"),
        })
    return records


def import_records(repo, records, source="arxiv"):
    """Convert raw records into Author/Publication objects inside the repo."""
    added = 0
    for r in records:
        ids = []
        for i, name in enumerate(r["authors"]):
            a = repo.find_author_by_name(name)
            if a is None:
                a = Author(repo.next_id("A", repo.authors), name)
                repo.add_author(a)
            if i == 0 and r["emails"] and not a.email:
                a.email = r["emails"][0]   # first email assumed to be first author's
            ids.append(a.id)
        pub = Publication(repo.next_id("P", repo.publications), r["title"], ids,
                          r["year"] or 0, r["area"], r["doi"], "journal", "", source)
        repo.add_publication(pub)
        added += 1
    return added


def collect(repo, query="machine learning", max_results=10):
    xml_text, label = fetch_arxiv_xml(query, max_results)
    records = parse_arxiv(xml_text)
    n = import_records(repo, records)
    return n, label
