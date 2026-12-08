"""In-memory store using dicts keyed by ID + an inverted index, persisted to JSON."""
import json
import os
from collections import defaultdict
from dataclasses import asdict
from datetime import date
from typing import Dict, Set

from .models import (ALLOWED_TRANSITIONS, Author, Conference, Journal,
                    Publication, Submission, SubmissionStatus)


class Repository:
    def __init__(self):
        # dict -> O(1) lookup by id
        self.authors: Dict[str, Author] = {}
        self.journals: Dict[str, Journal] = {}
        self.conferences: Dict[str, Conference] = {}
        self.publications: Dict[str, Publication] = {}
        self.submissions: Dict[str, Submission] = {}
        # inverted index: author id -> set of publication ids
        self.author_index: Dict[str, Set[str]] = defaultdict(set)

    # ---------- adders ----------
    def add_author(self, a: Author):
        self.authors[a.id] = a

    def add_journal(self, j: Journal):
        self.journals[j.id] = j

    def add_conference(self, c: Conference):
        self.conferences[c.id] = c

    def add_publication(self, p: Publication):
        self.publications[p.id] = p
        for aid in p.author_ids:
            self.author_index[aid].add(p.id)

    def find_author_by_name(self, name: str):
        name = name.strip().lower()
        for a in self.authors.values():
            if a.name.lower() == name:
                return a
        return None

    def next_id(self, prefix: str, table: dict) -> str:
        return f"{prefix}{len(table) + 1:03d}"

    # ---------- submission workflow ----------
    def submit_paper(self, title, author_ids, venue_id, area, on=None) -> Submission:
        sid = self.next_id("S", self.submissions)
        on = on or date.today().isoformat()
        s = Submission(sid, title, author_ids, venue_id, area, on)
        s.history.append((s.status.value, on, "Initial submission"))
        self.submissions[sid] = s
        return s

    def update_status(self, sid: str, new_status: SubmissionStatus, note="", on=None):
        s = self.submissions[sid]
        if new_status not in ALLOWED_TRANSITIONS[s.status]:
            raise ValueError(f"Cannot move {s.status.value} -> {new_status.value}")
        s.status = new_status
        s.history.append((new_status.value, on or date.today().isoformat(), note))
        return s

    def conference_schedule(self):
        """Conferences sorted by start date."""
        return sorted(self.conferences.values(), key=lambda c: c.start_date)

    # ---------- persistence ----------
    def save(self, folder="data"):
        os.makedirs(folder, exist_ok=True)
        def dump(name, table):
            rows = []
            for obj in table.values():
                d = asdict(obj)
                if isinstance(obj, Submission):
                    d["status"] = obj.status.value
                rows.append(d)
            with open(os.path.join(folder, name), "w") as f:
                json.dump(rows, f, indent=2)
        dump("authors.json", self.authors)
        dump("journals.json", self.journals)
        dump("conferences.json", self.conferences)
        dump("publications.json", self.publications)
        dump("submissions.json", self.submissions)

    @classmethod
    def load(cls, folder="data"):
        repo = cls()
        def read(name):
            p = os.path.join(folder, name)
            if not os.path.exists(p):
                return []
            with open(p) as f:
                return json.load(f)
        for d in read("authors.json"): repo.add_author(Author(**d))
        for d in read("journals.json"): repo.add_journal(Journal(**d))
        for d in read("conferences.json"): repo.add_conference(Conference(**d))
        for d in read("publications.json"): repo.add_publication(Publication(**d))
        for d in read("submissions.json"):
            d["status"] = SubmissionStatus(d["status"])
            d["history"] = [tuple(h) for h in d["history"]]
            repo.submissions[d["id"]] = Submission(**d)
        return repo
