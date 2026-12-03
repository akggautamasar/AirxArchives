# Optional PostgreSQL catalogue

The live Vercel frontend remains static and does not need a database or receive credentials. This read model is for operators who want indexed SQL queries and a normalized resource/relationship catalogue on a controlled host. The worker’s checkpoint database remains local SQLite. Do not point public traffic or the Vercel deployment at this container. Do not use the database owner account in an application.

## Install and load

Use your existing trusted PostgreSQL 17 or the supplied Docker Compose setup. Keep the database password out of Git. If using Compose, set a private `AIR_DB_PASSWORD`, then run:

```sh
docker compose -f deployment/postgres/compose.yaml up -d
docker compose -f deployment/postgres/compose.yaml ps
```

Have your private `PGSERVICE`/credential file point at the database. For Compose, the listener is localhost:55432, and the database and owner are `airarchives` and `airarchives_owner`. A configured PostgreSQL owner runs:

```sh
psql --set ON_ERROR_STOP=1 --file database/001_catalogue.sql
python3 scripts/build_site.py
python3 database/snapshot_sql.py | psql --set ON_ERROR_STOP=1
```

The snapshot loader replaces resources and typed edges in one transaction. It rejects malformed or empty payloads and missing edge targets; failures leave the previous snapshot intact. Repeat after an approved catalogue build. Only public metadata and relations are loaded, never editorial notes or user data.

Example queries:

```sql
SELECT title,path FROM archive.resource
WHERE search_document @@ websearch_to_tsquery('simple','desire')
ORDER BY ts_rank(search_document,websearch_to_tsquery('simple','desire')) DESC
LIMIT 20;

SELECT r.label, t.title, t.path FROM archive.relation r
JOIN archive.resource t ON t.path=r.target_path
WHERE r.source_path='/poetry/ghalib-8b037f2243e27acd/';
```

Use a separate role with only schema usage and SELECT grants for any authorized read service. To back up, use `pg_dump --format=custom` to a private destination and verify restoration in a separate database. The SQL migration and snapshot were tested in an embedded PostgreSQL runtime; no remote PostgreSQL host was provisioned.
