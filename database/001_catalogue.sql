-- A portable PostgreSQL read model for public catalogue metadata; Git remains authoritative.
BEGIN;
CREATE SCHEMA IF NOT EXISTS archive;
CREATE TABLE IF NOT EXISTS archive.resource (
  path text PRIMARY KEY CHECK (path ~ '^(/[a-z0-9-]+)+/$'),
  title text NOT NULL CHECK (length(title)>0),
  section smallint NOT NULL CHECK (section BETWEEN 1 AND 18),
  kind text NOT NULL,
  summary text NOT NULL,
  searchable_text text NOT NULL,
  aliases text[] NOT NULL DEFAULT '{}',
  languages text[] NOT NULL DEFAULT '{}',
  availability text NOT NULL CHECK (availability IN ('entry','source','readable','pending')),
  search_document tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('simple'::regconfig,title),'A') ||
    setweight(to_tsvector('simple'::regconfig,summary),'B') ||
    setweight(to_tsvector('simple'::regconfig,searchable_text),'C')
  ) STORED
);
CREATE INDEX IF NOT EXISTS resource_search ON archive.resource USING gin(search_document);
CREATE INDEX IF NOT EXISTS resource_language ON archive.resource USING gin(languages);
CREATE INDEX IF NOT EXISTS resource_browse ON archive.resource(section, availability, kind);
CREATE TABLE IF NOT EXISTS archive.relation (
  source_path text NOT NULL REFERENCES archive.resource(path) ON DELETE CASCADE,
  target_path text NOT NULL REFERENCES archive.resource(path) ON DELETE CASCADE,
  label text NOT NULL CHECK (length(trim(label))>0),
  PRIMARY KEY (source_path,target_path,label),
  CHECK (source_path<>target_path)
);
CREATE INDEX IF NOT EXISTS relation_incoming ON archive.relation(target_path);
CREATE TABLE IF NOT EXISTS archive.snapshot (
  single boolean PRIMARY KEY DEFAULT true CHECK (single),
  refreshed_at timestamptz NOT NULL DEFAULT now(),
  metadata jsonb NOT NULL
);
CREATE OR REPLACE FUNCTION archive.replace_catalogue(payload jsonb, graph jsonb, meta jsonb)
RETURNS void LANGUAGE plpgsql SET search_path=pg_catalog,archive AS $$
DECLARE
  supplied_resources integer;
  supplied_relations integer;
BEGIN
  IF jsonb_typeof(payload->'entries') IS DISTINCT FROM 'array'
     OR jsonb_typeof(graph->'edges') IS DISTINCT FROM 'array'
     OR jsonb_typeof(meta) IS DISTINCT FROM 'object' THEN
    RAISE EXCEPTION 'Invalid catalogue payload';
  END IF;
  supplied_resources := jsonb_array_length(payload->'entries');
  supplied_relations := jsonb_array_length(graph->'edges');
  IF supplied_resources=0 OR (meta->>'typed_edges')::int IS DISTINCT FROM supplied_relations THEN
    RAISE EXCEPTION 'Incomplete catalogue payload';
  END IF;
  PERFORM pg_advisory_xact_lock(321644518);
  CREATE TEMP TABLE next_resource (LIKE archive.resource INCLUDING ALL) ON COMMIT DROP;
  CREATE TEMP TABLE next_relation (source_path text, target_path text, label text, PRIMARY KEY (source_path,target_path,label)) ON COMMIT DROP;
  INSERT INTO next_resource(path,title,section,kind,summary,searchable_text,aliases,languages,availability)
  SELECT path,title,section,kind,summary,
         concat_ws(' ',search_text,array_to_string(aliases,' '),array_to_string(langs,' ')),
         aliases,langs,availability
  FROM jsonb_to_recordset(payload->'entries') AS r(path text,title text,section smallint,kind text,summary text,"text" text,aliases text[],langs text[],availability text)
       CROSS JOIN LATERAL (SELECT r."text" AS search_text) AS t;
  INSERT INTO next_relation
  SELECT e->>'from',e->>'to',e->>'label' FROM jsonb_array_elements(graph->'edges') e;
  IF EXISTS (
    SELECT 1 FROM next_relation n LEFT JOIN next_resource s ON s.path=n.source_path
      LEFT JOIN next_resource t ON t.path=n.target_path WHERE s.path IS NULL OR t.path IS NULL
  ) THEN RAISE EXCEPTION 'Relation target is not in catalogue'; END IF;
  DELETE FROM archive.relation;
  DELETE FROM archive.resource WHERE path NOT IN (SELECT path FROM next_resource);
  INSERT INTO archive.resource(path,title,section,kind,summary,searchable_text,aliases,languages,availability)
  SELECT path,title,section,kind,summary,searchable_text,aliases,languages,availability FROM next_resource
  ON CONFLICT(path) DO UPDATE SET title=excluded.title,section=excluded.section,kind=excluded.kind,summary=excluded.summary,
    searchable_text=excluded.searchable_text,aliases=excluded.aliases,languages=excluded.languages,availability=excluded.availability;
  INSERT INTO archive.relation SELECT * FROM next_relation;
  INSERT INTO archive.snapshot(single,metadata) VALUES (true,meta)
    ON CONFLICT(single) DO UPDATE SET refreshed_at=now(),metadata=excluded.metadata;
  DROP TABLE next_relation;
  DROP TABLE next_resource;
END;
$$;
REVOKE ALL ON FUNCTION archive.replace_catalogue(jsonb,jsonb,jsonb) FROM PUBLIC;
COMMIT;
