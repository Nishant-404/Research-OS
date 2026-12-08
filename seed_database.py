"""Import the original sample_data.py records into the new SQLite schema."""
from app import app, db, Researcher, Journal, Conference, Publication, Submission
from legacy.models import Author, Journal as OldJournal, Conference as OldConference, Publication as OldPublication
from legacy.models import SubmissionStatus
from legacy.repository import Repository
from legacy.sample_data import seed

with app.app_context():
    db.create_all()
    if Researcher.query.first() or Publication.query.first():
        print('Database already contains records; seed skipped.')
    else:
        old = Repository(); seed(old)
        author_map = {}
        for a in old.authors.values():
            item = Researcher(name=a.name, email=a.email or None, affiliation=a.affiliation, orcid=a.orcid)
            db.session.add(item); db.session.flush(); author_map[a.id] = item
        journal_map = {}
        for j in old.journals.values():
            item = Journal(name=j.name, publisher=j.publisher, issn=j.issn)
            db.session.add(item); db.session.flush(); journal_map[j.id] = item
        conf_map = {}
        for c in old.conferences.values():
            item = Conference(name=c.name, location=c.location, start_date=c.start_date,
                end_date=c.end_date, submission_deadline=c.submission_deadline)
            db.session.add(item); db.session.flush(); conf_map[c.id] = item
        for p in old.publications.values():
            item = Publication(title=p.title, year=p.year, area=p.area, doi=p.doi or None,
                venue_type=p.venue_type, source=p.source,
                conference_id=conf_map[p.venue_id].id if p.venue_type == 'conference' and p.venue_id in conf_map else None,
                journal_id=journal_map[p.venue_id].id if p.venue_type == 'journal' and p.venue_id in journal_map else None)
            item.authors = [author_map[x] for x in p.author_ids if x in author_map]
            db.session.add(item)
        for s in old.submissions.values():
            db.session.add(Submission(title=s.title, area=s.area, submitted_on=s.submitted_on,
                status=s.status.value, conference_id=conf_map[s.venue_id].id if s.venue_id in conf_map else None,
                authors=[author_map[x] for x in s.author_ids if x in author_map]))
        db.session.commit()
        print(f'Seeded {Researcher.query.count()} researchers, {Publication.query.count()} publications, '
              f'{Conference.query.count()} conferences and {Submission.query.count()} submissions.')
