"""Core data models: dataclasses + Enum for submission workflow."""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class SubmissionStatus(Enum):
    SUBMITTED = "Submitted"
    UNDER_REVIEW = "Under Review"
    REVISION = "Revision Requested"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"


# Allowed workflow transitions (a simple state machine stored as dict of sets)
ALLOWED_TRANSITIONS = {
    SubmissionStatus.SUBMITTED: {SubmissionStatus.UNDER_REVIEW, SubmissionStatus.REJECTED},
    SubmissionStatus.UNDER_REVIEW: {SubmissionStatus.ACCEPTED, SubmissionStatus.REJECTED,
                                    SubmissionStatus.REVISION},
    SubmissionStatus.REVISION: {SubmissionStatus.UNDER_REVIEW, SubmissionStatus.REJECTED},
    SubmissionStatus.ACCEPTED: set(),
    SubmissionStatus.REJECTED: set(),
}


@dataclass
class Author:
    id: str
    name: str
    email: str = ""
    affiliation: str = ""
    orcid: str = ""
    research_areas: List[str] = field(default_factory=list)


@dataclass
class Journal:
    id: str
    name: str
    publisher: str = ""
    issn: str = ""


@dataclass
class Conference:
    id: str
    name: str
    location: str = ""
    start_date: str = ""          # YYYY-MM-DD
    end_date: str = ""
    submission_deadline: str = ""


@dataclass
class Publication:
    id: str
    title: str
    author_ids: List[str]
    year: int
    area: str = ""
    doi: str = ""
    venue_type: str = "conference"   # "conference" | "journal"
    venue_id: str = ""
    source: str = "manual"           # manual | arxiv | ...


@dataclass
class Submission:
    id: str
    title: str
    author_ids: List[str]
    venue_id: str
    area: str
    submitted_on: str
    status: SubmissionStatus = SubmissionStatus.SUBMITTED
    # list of (status_value, date, note) -> full audit trail
    history: List[tuple] = field(default_factory=list)
