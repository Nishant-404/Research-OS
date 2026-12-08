"""All regular-expression extraction lives here."""
import re

DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
ORCID_RE = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")
PAGES_RE = re.compile(r"\bpp?\.?\s*(\d+)\s*[-–]\s*(\d+)\b", re.IGNORECASE)
VOL_ISSUE_RE = re.compile(r"\bvol(?:ume)?\.?\s*(\d+)\s*(?:,|\s)\s*(?:no|issue)\.?\s*(\d+)\b",
                          re.IGNORECASE)
ARXIV_ID_RE = re.compile(r"\barXiv:\s*(\d{4}\.\d{4,5})(?:v\d+)?\b", re.IGNORECASE)


def extract_dois(text):
    # strip trailing punctuation that is not part of the DOI
    return [m.rstrip(".,;)") for m in DOI_RE.findall(text)]


def extract_emails(text):
    return EMAIL_RE.findall(text)


def extract_years(text):
    return [int(y) for y in YEAR_RE.findall(text)]


def extract_orcids(text):
    return ORCID_RE.findall(text)


def extract_pages(text):
    return [(int(a), int(b)) for a, b in PAGES_RE.findall(text)]


def extract_vol_issue(text):
    return [(int(a), int(b)) for a, b in VOL_ISSUE_RE.findall(text)]


def extract_all(text):
    return {
        "dois": extract_dois(text),
        "emails": extract_emails(text),
        "years": extract_years(text),
        "orcids": extract_orcids(text),
        "pages": extract_pages(text),
        "volume_issue": extract_vol_issue(text),
        "arxiv_ids": ARXIV_ID_RE.findall(text),
    }


if __name__ == "__main__":
    sample = ("Smith, J. (2021). Deep nets. Vol. 12, No. 3, pp. 45-67. "
              "doi:10.1145/3366423.3380211. Contact: j.smith@iisc.ac.in, "
              "ORCID 0000-0002-1825-0097. arXiv:2101.00001v2")
    for k, v in extract_all(sample).items():
        print(f"{k:13}: {v}")
