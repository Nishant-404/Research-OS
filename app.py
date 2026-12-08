from datetime import datetime
import json
import re
import time
import xml.etree.ElementTree as ET

import requests
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

app = Flask(__name__)
app.config['SECRET_KEY'] = 'researchos-local-workspace-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///research_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
app.jinja_env.filters['from_json'] = json.loads

publication_authors = db.Table(
    'publication_authors',
    db.Column('publication_id', db.Integer, db.ForeignKey('publications.id'), primary_key=True),
    db.Column('researcher_id', db.Integer, db.ForeignKey('researchers.id'), primary_key=True),
)
submission_authors = db.Table(
    'submission_authors',
    db.Column('submission_id', db.Integer, db.ForeignKey('submissions.id'), primary_key=True),
    db.Column('researcher_id', db.Integer, db.ForeignKey('researchers.id'), primary_key=True),
)

class Researcher(db.Model):
    __tablename__ = 'researchers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(160), unique=True)
    affiliation = db.Column(db.String(200))
    orcid = db.Column(db.String(40))
    publications = db.relationship('Publication', secondary=publication_authors, back_populates='authors')

class Journal(db.Model):
    __tablename__ = 'journals'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(220), nullable=False)
    publisher = db.Column(db.String(160))
    issn = db.Column(db.String(40))

class Conference(db.Model):
    __tablename__ = 'conferences'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(220), nullable=False)
    location = db.Column(db.String(160))
    start_date = db.Column(db.String(10))
    end_date = db.Column(db.String(10))
    submission_deadline = db.Column(db.String(10))
    submissions = db.relationship('Submission', back_populates='conference')

class Publication(db.Model):
    __tablename__ = 'publications'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False)
    year = db.Column(db.Integer)
    area = db.Column(db.String(120))
    doi = db.Column(db.String(180), index=True)
    venue_type = db.Column(db.String(30), default='journal')
    source = db.Column(db.String(40), default='manual')
    journal_id = db.Column(db.Integer, db.ForeignKey('journals.id'))
    conference_id = db.Column(db.Integer, db.ForeignKey('conferences.id'))
    authors = db.relationship('Researcher', secondary=publication_authors, back_populates='publications')
    journal = db.relationship('Journal')
    conference = db.relationship('Conference')

class Submission(db.Model):
    __tablename__ = 'submissions'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False)
    area = db.Column(db.String(120))
    submitted_on = db.Column(db.String(10), default=lambda: datetime.now().date().isoformat())
    status = db.Column(db.String(40), default='Submitted')
    conference_id = db.Column(db.Integer, db.ForeignKey('conferences.id'))
    conference = db.relationship('Conference', back_populates='submissions')
    authors = db.relationship('Researcher', secondary=submission_authors)

class PendingPaper(db.Model):
    __tablename__ = 'pending_papers'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False)
    year = db.Column(db.Integer)
    doi = db.Column(db.String(180), index=True)
    source = db.Column(db.String(40), nullable=False)
    authors_json = db.Column(db.Text, default='[]')
    abstract = db.Column(db.Text)
    url = db.Column(db.String(500))
    venue_name = db.Column(db.String(220))
    venue_type = db.Column(db.String(30), default='journal')
    status = db.Column(db.String(20), default='pending', index=True)
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)


def clean_doi(value):
    value = (value or '').strip()
    value = re.sub(r'^https?://(dx\.)?doi\.org/', '', value, flags=re.I)
    return value or None


def title_key(value):
    return re.sub(r'[^a-z0-9]+', '', (value or '').lower())


def is_duplicate(title, doi):
    doi = clean_doi(doi)
    if doi and Publication.query.filter(func.lower(Publication.doi) == doi.lower()).first():
        return True
    key = title_key(title)
    if key:
        for p in Publication.query.with_entities(Publication.title).all():
            if title_key(p[0]) == key:
                return True
    return False


def add_pending(records, source):
    added = 0
    for record in records:
        title = (record.get('title') or '').strip()
        if not title or is_duplicate(title, record.get('doi')):
            continue
        key = title_key(title)
        existing = False
        for item in PendingPaper.query.filter_by(status='pending').all():
            if (record.get('doi') and item.doi and (clean_doi(record.get('doi')) or '').lower() == (clean_doi(item.doi) or '').lower()) or title_key(item.title) == key:
                existing = True
                break
        if existing:
            continue
        db.session.add(PendingPaper(
            title=title[:500], year=record.get('year'), doi=clean_doi(record.get('doi')),
            source=source, authors_json=json.dumps(record.get('authors') or []),
            abstract=(record.get('abstract') or '')[:12000], url=record.get('url') or '',
            venue_name=(record.get('venue_name') or '')[:220], venue_type=record.get('venue_type') or 'journal'
        ))
        added += 1
    db.session.commit()
    return added


def fetch_openalex(query, limit):
    url = 'https://api.openalex.org/works'
    params = {'search': query, 'per-page': limit, 'select': 'title,publication_year,doi,authorships,primary_location'}
    response = requests.get(url, params=params, timeout=25, headers={'User-Agent': 'ResearchOS/1.0'})
    response.raise_for_status()
    output = []
    for item in response.json().get('results', []):
        authors = [a.get('author', {}).get('display_name', '') for a in item.get('authorships', [])]
        source_info = (item.get('primary_location') or {}).get('source') or {}
        venue = source_info.get('display_name', '')
        venue_type = source_info.get('type', 'journal')
        output.append({'title': item.get('title'), 'year': item.get('publication_year'), 'doi': item.get('doi'),
                       'authors': [a for a in authors if a], 'abstract': '', 'venue_name': venue,
                       'venue_type': venue_type if venue_type in ('journal', 'conference') else 'journal',
                       'url': item.get('doi') or item.get('id')})
    return output


def fetch_crossref(query, limit):
    response = requests.get('https://api.crossref.org/works', params={'query': query, 'rows': limit},
                            timeout=25, headers={'User-Agent': 'ResearchOS/1.0 (mailto:researchos@example.com)'})
    response.raise_for_status()
    output = []
    for item in response.json().get('message', {}).get('items', []):
        authors = [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in item.get('author', [])]
        date_parts = (item.get('published-print') or item.get('published-online') or item.get('created') or {}).get('date-parts', [[]])
        year = date_parts[0][0] if date_parts and date_parts[0] else None
        abstract = re.sub('<[^>]+>', ' ', item.get('abstract') or '')
        output.append({'title': (item.get('title') or [''])[0], 'year': year, 'doi': item.get('DOI'),
                       'authors': [a for a in authors if a], 'abstract': abstract,
                       'venue_name': (item.get('container-title') or [''])[0],
                       'venue_type': 'conference' if item.get('type') == 'proceedings-article' else 'journal',
                       'url': item.get('URL') or ''})
    return output


def fetch_arxiv(query, limit):
    response = requests.get('https://export.arxiv.org/api/query', params={
        'search_query': f'all:{query}', 'start': 0, 'max_results': limit,
        'sortBy': 'relevance', 'sortOrder': 'descending'
    }, timeout=30, headers={'User-Agent': 'ResearchOS/1.0'})
    response.raise_for_status()
    root = ET.fromstring(response.text)
    ns = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}
    output = []
    for entry in root.findall('a:entry', ns):
        published = entry.findtext('a:published', '', ns)
        doi = entry.findtext('x:doi', '', ns)
        authors = [a.findtext('a:name', '', ns) for a in entry.findall('a:author', ns)]
        output.append({'title': ' '.join(entry.findtext('a:title', '', ns).split()),
                       'year': int(published[:4]) if published[:4].isdigit() else None,
                       'doi': doi, 'authors': authors,
                       'abstract': ' '.join(entry.findtext('a:summary', '', ns).split()),
                       'venue_name': '', 'venue_type': 'preprint',
                       'url': entry.findtext('a:id', '', ns)})
    return output


@app.route('/')
def dashboard():
    stats = {'researchers': Researcher.query.count(), 'publications': Publication.query.count(),
             'journals': Journal.query.count(), 'conferences': Conference.query.count(),
             'submissions': Submission.query.count(), 'pending': PendingPaper.query.filter_by(status='pending').count()}
    year_rows = (db.session.query(Publication.year, func.count(Publication.id)).filter(Publication.year.isnot(None))
                 .group_by(Publication.year).order_by(Publication.year).all())
    area_rows = (db.session.query(Publication.area, func.count(Publication.id))
                 .filter(Publication.area.isnot(None), Publication.area != '').group_by(Publication.area)
                 .order_by(func.count(Publication.id).desc()).limit(6).all())
    recent = Publication.query.order_by(Publication.id.desc()).limit(6).all()
    return render_template('dashboard.html', stats=stats, years=year_rows, areas=area_rows, recent=recent)


@app.route('/researchers', methods=['GET', 'POST'])
def researchers():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Researcher name is required.', 'error')
        else:
            db.session.add(Researcher(name=name, email=request.form.get('email', '').strip() or None,
                                      affiliation=request.form.get('affiliation', '').strip(), orcid=request.form.get('orcid', '').strip()))
            try:
                db.session.commit(); flash('Researcher added.', 'success')
            except IntegrityError:
                db.session.rollback(); flash('That email address is already registered.', 'error')
        return redirect(url_for('researchers'))
    return render_template('researchers.html', researchers=Researcher.query.order_by(Researcher.name).all())


@app.route('/publications', methods=['GET', 'POST'])
def publications():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        if not title:
            flash('Publication title is required.', 'error')
        elif is_duplicate(title, request.form.get('doi')):
            flash('This publication already exists (matching title or DOI).', 'error')
        else:
            p = Publication(title=title, year=int(request.form['year']) if request.form.get('year') else None,
                            area=request.form.get('area', '').strip(), doi=clean_doi(request.form.get('doi')),
                            source='manual', venue_type=request.form.get('venue_type', 'journal'))
            for rid in request.form.getlist('authors'):
                author = db.session.get(Researcher, int(rid))
                if author: p.authors.append(author)
            if p.venue_type == 'conference' and request.form.get('conference_id'):
                p.conference_id = int(request.form['conference_id'])
            if p.venue_type == 'journal' and request.form.get('journal_id'):
                p.journal_id = int(request.form['journal_id'])
            db.session.add(p); db.session.commit(); flash('Publication added.', 'success')
        return redirect(url_for('publications'))
    search_text = request.args.get('q', '').strip()
    query = Publication.query
    if search_text:
        query = query.filter(or_(Publication.title.ilike(f'%{search_text}%'), Publication.doi.ilike(f'%{search_text}%'), Publication.area.ilike(f'%{search_text}%')))
    rows = query.order_by(Publication.year.desc().nullslast(), Publication.title).all()
    return render_template('publications.html', publications=rows, search_text=search_text, researchers=Researcher.query.order_by(Researcher.name).all(),
                           journals=Journal.query.order_by(Journal.name).all(), conferences=Conference.query.order_by(Conference.name).all())


@app.route('/journals', methods=['GET', 'POST'])
def journals():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if name:
            db.session.add(Journal(name=name, publisher=request.form.get('publisher', '').strip(), issn=request.form.get('issn', '').strip()))
            db.session.commit(); flash('Journal added.', 'success')
        return redirect(url_for('journals'))
    return render_template('journals.html', journals=Journal.query.order_by(Journal.name).all())


@app.route('/conferences', methods=['GET', 'POST'])
def conferences():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if name:
            db.session.add(Conference(name=name, location=request.form.get('location', '').strip(),
                start_date=request.form.get('start_date', ''), end_date=request.form.get('end_date', ''),
                submission_deadline=request.form.get('submission_deadline', '')))
            db.session.commit(); flash('Conference added.', 'success')
        return redirect(url_for('conferences'))
    return render_template('conferences.html', conferences=Conference.query.order_by(Conference.start_date).all())


@app.route('/submissions', methods=['GET', 'POST'])
def submissions():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        if title:
            db.session.add(Submission(title=title, area=request.form.get('area', '').strip(),
                conference_id=int(request.form['conference_id']) if request.form.get('conference_id') else None))
            db.session.commit(); flash('Submission recorded.', 'success')
        return redirect(url_for('submissions'))
    return render_template('submissions.html', submissions=Submission.query.order_by(Submission.id.desc()).all(),
                           conferences=Conference.query.order_by(Conference.name).all())


@app.route('/collection', methods=['GET', 'POST'])
def collection():
    if request.method == 'POST':
        query = request.form.get('query', '').strip()
        sources = request.form.getlist('sources')
        try:
            limit = max(1, min(int(request.form.get('limit', 10)), 25))
        except ValueError:
            limit = 10
        if not query:
            flash('Enter a topic or keywords to search.', 'error')
        elif not sources:
            flash('Select at least one research source.', 'error')
        else:
            fetchers = {'OpenAlex': fetch_openalex, 'Crossref': fetch_crossref, 'arXiv': fetch_arxiv}
            total = 0
            for source in sources:
                try:
                    records = fetchers[source](query, limit)
                    total += add_pending(records, source)
                    flash(f'{source}: found {len(records)} results; {total} new item(s) added to approvals so far.', 'success')
                except requests.RequestException as exc:
                    flash(f'{source} could not be reached: {exc}', 'error')
                except Exception as exc:
                    flash(f'{source} returned an error: {exc}', 'error')
            if total == 0:
                flash('No new papers were added. Results may already exist or the sources returned no matches.', 'info')
        return redirect(url_for('approvals'))
    return render_template('collection.html', pending_count=PendingPaper.query.filter_by(status='pending').count())


@app.route('/approvals')
def approvals():
    pending = PendingPaper.query.filter_by(status='pending').order_by(PendingPaper.collected_at.desc()).all()
    return render_template('approvals.html', papers=pending)


@app.route('/approvals/<int:paper_id>/<action>', methods=['POST'])
def approval_action(paper_id, action):
    paper = db.session.get(PendingPaper, paper_id)
    if not paper or paper.status != 'pending' or action not in ('accept', 'decline'):
        flash('That approval item is no longer available.', 'error')
        return redirect(url_for('approvals'))
    if action == 'decline':
        paper.status = 'declined'
        db.session.commit()
        flash('Paper declined. It was not added to the publication library.', 'success')
        return redirect(url_for('approvals'))
    if is_duplicate(paper.title, paper.doi):
        paper.status = 'declined'
        db.session.commit()
        flash('This paper already exists in the library, so it was not imported.', 'error')
        return redirect(url_for('approvals'))
    authors = []
    for name in json.loads(paper.authors_json or '[]'):
        name = (name or '').strip()
        if not name: continue
        author = Researcher.query.filter(func.lower(Researcher.name) == name.lower()).first()
        if not author:
            author = Researcher(name=name)
            db.session.add(author)
        authors.append(author)
    venue_type = paper.venue_type or 'journal'
    journal_id = None
    conference_id = None
    if paper.venue_name and venue_type == 'journal':
        journal = Journal.query.filter(func.lower(Journal.name) == paper.venue_name.lower()).first()
        if not journal:
            journal = Journal(name=paper.venue_name)
            db.session.add(journal); db.session.flush()
        journal_id = journal.id
    elif paper.venue_name and venue_type == 'conference':
        conference = Conference.query.filter(func.lower(Conference.name) == paper.venue_name.lower()).first()
        if not conference:
            conference = Conference(name=paper.venue_name)
            db.session.add(conference); db.session.flush()
        conference_id = conference.id
    publication = Publication(title=paper.title, year=paper.year, doi=clean_doi(paper.doi),
                              source=paper.source.lower(), venue_type=venue_type, journal_id=journal_id,
                              conference_id=conference_id, authors=authors)
    db.session.add(publication)
    paper.status = 'accepted'
    db.session.commit()
    flash('Paper accepted and added to Publications.', 'success')
    return redirect(url_for('approvals'))


EDIT_FIELDS = {
    'researcher': [('name', 'Full name', 'text'), ('email', 'Email', 'email'), ('affiliation', 'Affiliation', 'text'), ('orcid', 'ORCID', 'text')],
    'journal': [('name', 'Journal name', 'text'), ('publisher', 'Publisher', 'text'), ('issn', 'ISSN', 'text')],
    'conference': [('name', 'Conference name', 'text'), ('location', 'Location', 'text'), ('start_date', 'Start date', 'date'), ('end_date', 'End date', 'date'), ('submission_deadline', 'Submission deadline', 'date')],
    'publication': [('title', 'Title', 'text'), ('year', 'Year', 'number'), ('area', 'Research area', 'text'), ('doi', 'DOI', 'text')],
    'submission': [('title', 'Paper title', 'text'), ('area', 'Research area', 'text'), ('submitted_on', 'Submitted on', 'date'), ('status', 'Status', 'text')],
}
EDIT_MODELS = {'researcher': Researcher, 'journal': Journal, 'conference': Conference, 'publication': Publication, 'submission': Submission}


@app.route('/edit/<kind>/<int:item_id>', methods=['GET', 'POST'])
def edit_record(kind, item_id):
    model = EDIT_MODELS.get(kind)
    if not model: return redirect(url_for('dashboard'))
    item = db.session.get(model, item_id)
    if not item:
        flash('Record not found.', 'error'); return redirect(url_for('dashboard'))
    fields = EDIT_FIELDS[kind]
    if request.method == 'POST':
        for field, _, field_type in fields:
            value = request.form.get(field, '').strip()
            if field_type == 'number': value = int(value) if value else None
            setattr(item, field, value or None if field_type != 'number' else value)
        if kind == 'publication': item.doi = clean_doi(item.doi)
        try:
            db.session.commit(); flash('Record updated.', 'success')
        except IntegrityError:
            db.session.rollback(); flash('Could not save. Check for duplicate email or DOI.', 'error')
        return redirect(url_for(kind + 's' if kind != 'submission' else 'submissions'))
    values = [{'name': f, 'label': label, 'type': typ, 'value': getattr(item, f) or ''} for f, label, typ in fields]
    return render_template('edit_record.html', kind=kind.title(), item=item, fields=values)


@app.route('/delete/<kind>/<int:item_id>', methods=['POST'])
def delete_record(kind, item_id):
    model = EDIT_MODELS.get(kind)
    if not model: return redirect(url_for('dashboard'))
    item = db.session.get(model, item_id)
    if item:
        db.session.delete(item)
        try:
            db.session.commit(); flash('Record deleted.', 'success')
        except IntegrityError:
            db.session.rollback(); flash('This record is linked to other records and cannot be deleted yet.', 'error')
    return redirect(url_for(kind + 's' if kind != 'submission' else 'submissions'))


@app.route('/analytics')
def analytics():
    year_rows = (db.session.query(Publication.year, func.count(Publication.id)).filter(Publication.year.isnot(None))
                 .group_by(Publication.year).order_by(Publication.year).all())
    area_rows = (db.session.query(Publication.area, func.count(Publication.id))
                 .filter(Publication.area.isnot(None), Publication.area != '').group_by(Publication.area)
                 .order_by(func.count(Publication.id).desc()).limit(10).all())
    author_rows = (db.session.query(Researcher.name, func.count(publication_authors.c.publication_id).label('total'))
                   .join(publication_authors).group_by(Researcher.id).order_by(func.count(publication_authors.c.publication_id).desc()).limit(8).all())
    source_rows = (db.session.query(Publication.source, func.count(Publication.id))
                   .group_by(Publication.source).order_by(func.count(Publication.id).desc()).all())
    return render_template('analytics.html', years=year_rows, areas=area_rows, authors=author_rows, sources=source_rows,
                           total=Publication.query.count())


@app.route('/health')
def health():
    return {'status': 'ok', 'database': 'connected'}


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
