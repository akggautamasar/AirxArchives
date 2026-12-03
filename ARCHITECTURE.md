# Architecture

AirArchives serves its public reading experience as static files on Vercel. It builds without a model, database service, credentials, or package manager. The repository remains the publication source of truth. Public data and local editorial state are separate.

| Layer | Implementation |
| --- | --- |
| Source corpus | Pinned Ghalib edition, original Unicode/raw records, source identity and licensing in `data/poetry` |
| Editorial data | Contextual annotations indexed by exact source position; link-only catalogues for rights-restricted writers; source-linked articles |
| Publication | `scripts/build_site.py` renders all 18 shelves, poet pages, Hindi reading, dictionary, learning, and public data manifests |
| Discovery | Ranked, paginated browser search across scripts, local search history, section/language/status filters, typed graph, timelines, and daily readings |
| Personal workspace | Bookmarks, notes, reading history, selected passages and vocabulary kept in browser storage, with user-initiated JSON export |
| Administration | Trusted-shell CLI, SQLite WAL state, import and enrichment jobs with checkpoint/pause/resume/retry, source and review records, and backups |
| Optional SQL mirror | PostgreSQL migration, transactional snapshot loader and loopback-only Docker Compose for authorized operators |

The site never automatically publishes a worker's draft. Review source accuracy, rights, and any model-generated material; a source hash or structural validation is not literary verification. See [operations](docs/operations.md), [SQL deployment](docs/postgres.md), and [publication](DEPLOYMENT.md).
