# ResearchOS — Phase 2

A local, single-administrator academic research management web application built with Flask, SQLite and SQLAlchemy.

## Run on Windows

1. Extract this folder.
2. Double-click `run.bat`.
3. Wait for dependencies to install and the server to start.
4. Open `http://127.0.0.1:5000` in your browser.
5. Keep the command window open while using the application.

The first run creates a local virtual environment and SQLite database. Existing Phase 1 database records are retained. The database file is stored in the Flask `instance` folder.

## Phase 2 features

- Dashboard with counts and publication trends
- Researcher, journal, conference, publication and submission records
- Add, edit and delete controls for the main records
- Publication search by title, DOI or research area
- Analytics for publication years, research areas, contributing researchers and sources
- Research collection through OpenAlex, Crossref and arXiv APIs
- Simple approval queue: **Accept** imports a paper; **Decline** keeps it out of the publication library
- Basic duplicate checks by DOI and normalized title

## API collection

The Data Collection page queries official API endpoints from OpenAlex, Crossref and arXiv. Select the sources, enter a topic, and choose a result limit. Search results are stored as pending approvals; they are not added to Publications until accepted.

Google Scholar is not scraped. It does not provide an official public bulk-search API for this workflow.

## Notes

- This is a local single-user application; it does not include internet-facing authentication or multi-user permissions.
- API searches require an internet connection.
- SQLite data is stored locally and is not sent to a hosted server by ResearchOS.
- Back up the `instance/research_system.db` file to preserve your records.
