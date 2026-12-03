#!/usr/bin/env python3
"""Local AirArchives operator. No unauthenticated admin server, no automatic publication."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import math
import urllib.error
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import enrich_poetry as poetry

VALID_ID = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
PUBLIC_RIGHTS = {"CC0-1.0", "Public Domain", "PDM-1.0"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('queued','running','paused','cancelled','completed','completed_with_errors')),
    options TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    item_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending','running','done','failed','skipped')),
    attempts INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    PRIMARY KEY(job_id,item_id)
);
CREATE TABLE IF NOT EXISTS reviews (
    record_id TEXT NOT NULL,
    annotation_sha TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('checked','needs_correction')),
    note TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY(record_id,annotation_sha)
);
CREATE TABLE IF NOT EXISTS catalogue (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    rights TEXT NOT NULL,
    metadata TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS source (
    url TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS citation (
    record_id TEXT NOT NULL REFERENCES catalogue(id) ON DELETE CASCADE,
    url TEXT NOT NULL REFERENCES source(url),
    PRIMARY KEY(record_id,url)
);
"""

def out(v):
    print(json.dumps(v, ensure_ascii=False, indent=2))

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def digest(v):
    return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def valid_https(url):
    if not isinstance(url, str) or not url.startswith("https://") or any(c.isspace() for c in url):
        return False
    try:
        u = urlsplit(url)
        return bool(u.hostname and not u.username and not u.password)
    except ValueError:
        return False

def db_open(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("State path must not be a symlink")
    if not path.exists():
        try:
            with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"):
                pass
        except FileExistsError:
            pass
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    return conn

def index_file(root, entry):
    path = root / "data/poetry/generated"
    file = (path / entry["file"]).resolve()
    if not file.is_relative_to(path.resolve()):
        raise ValueError("Source record path escapes generated directory")
    return file

def inventory(root):
    data = root / "data/poetry"
    records = {}
    for entry in read(data / "generated/index.json"):
        rid = entry["id"]
        if not VALID_ID.fullmatch(rid) or rid in records:
            raise ValueError("Invalid or duplicate source record ID: " + rid)
        record = read(index_file(root, entry))
        if rid != record["id"] or record.get("rights") not in PUBLIC_RIGHTS or not valid_https(record.get("source_url")):
            raise ValueError("Source identity, rights or provenance mismatch: " + rid)
        if record.get("raw_pollen") is not None and record.get("source_blob_sha"):
            raw=record["raw_pollen"].encode("utf-8")
            git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
            if git_blob!=record["source_blob_sha"]:
                raise ValueError("Original source blob hash does not match: " + rid)
        records[rid] = record
    overlays = {}
    for path in sorted((data / "annotations").glob("*.json")):
        for value in read(path):
            rid = value.get("record_id") or value["id"]
            if rid in overlays or rid not in records:
                raise ValueError("Duplicate or orphan annotation: " + rid)
            overlays[rid] = value
    counts = Counter()
    items = []
    for rid, record in records.items():
        annotation = overlays.get(rid)
        state, detail, tokens, line_count = "ready", "", 0, 0
        try:
            line_count = len(poetry.source_lines(poetry.blocks_for(record)))
        except ValueError:
            state = "markup_review"
            detail = "Source markup requires editorial review"
        if annotation:
            try:
                if annotation.get("source_blob_sha") and record.get("source_blob_sha") and annotation["source_blob_sha"]!=record["source_blob_sha"]:
                    raise ValueError("Annotation has a different source blob revision")
                tokens = poetry.validate(record, annotation)
                state = "structurally_complete"
            except (ValueError, TypeError, IndexError, KeyError) as exc:
                state = "partial_annotation"
                detail = str(exc)
        counts[state] += 1
        items.append({"id": rid, "title": record.get("title_ur", rid), "state": state,
                      "words": tokens, "lines": line_count, "detail": detail,
                      "hash": digest(annotation) if annotation else None})
    items.sort(key=lambda x: (records[x["id"]].get("type") != "ghazal", x["lines"], x["id"]))
    return records, overlays, dict(counts), items

def catalogue_rows(root, inv):
    records, overlays, _, items = inv
    item_by_id = {x["id"]: x for x in items}
    for rid, value in records.items():
        status = item_by_id[rid]
        yield {"id": rid, "kind": "poetry", "title": status["title"],
               "rights": value["rights"], "sources": [value["source_url"]],
               "data": {"author": value.get("author_id"), "type": value.get("type"),
                        "source_revision": value.get("source_commit"),
                        "source_digest": value.get("source_blob_sha"),
                        "annotation_sha": status["hash"], "state": status["state"],
                        "word_count": status["words"]}}
    for path in sorted((root / "data/poetry/collections").glob("*.json")):
        collection = read(path)
        if not isinstance(collection, dict):
            continue
        for work in collection.get("works", []):
            if work.get("source") and "note_hi" in work:
                # Link-only public catalogue: export only explicitly permitted metadata.
                yield {"id": f"{path.stem}-{work['id']}", "kind": "reading-guide",
                       "title": work["title"], "rights": "link-only", "sources": [work["source"]],
                       "data": {"poet": collection.get("poet"), "type": work.get("kind")}}
    for path in sorted((root / "data/knowledge").glob("*entries.json")):
        for value in read(path):
            yield {"id": value["id"], "kind": "idea", "title": value["title"],
                   "rights": "editorial metadata", "sources": value["sources"],
                   "data": {"section": value["section"], "status": value.get("status")}}

def validate_catalogue(inv, root):
    rows = list(catalogue_rows(root, inv))
    ids = set()
    for row in rows:
        rid = row["id"]
        if not VALID_ID.fullmatch(rid) or rid in ids:
            raise ValueError("Duplicate or invalid consolidated record ID: " + rid)
        ids.add(rid)
        if not row["sources"] or not all(valid_https(url) for url in row["sources"]):
            raise ValueError("Missing or invalid source link: " + rid)
        if not row.get("title"):
            raise ValueError("Missing title: " + rid)
    return rows

def sync(conn, rows):
    with conn:
        conn.execute("DELETE FROM catalogue")
        conn.execute("DELETE FROM source")
        for row in rows:
            conn.execute("INSERT INTO catalogue VALUES (?,?,?,?,?)", (row["id"], row["kind"], row["title"],
                         row["rights"], json.dumps(row["data"], ensure_ascii=False)))
            for url in sorted(set(row["sources"])):
                conn.execute("INSERT OR IGNORE INTO source VALUES (?)", (url,))
                conn.execute("INSERT INTO citation VALUES (?,?)", (row["id"], url))

def export_rows(conn):
    for row in conn.execute("SELECT * FROM catalogue ORDER BY id"):
        item = dict(row)
        item["sources"] = [r[0] for r in conn.execute("SELECT url FROM citation WHERE record_id=? ORDER BY url", (row["id"],))]
        item["data"] = json.loads(item.pop("metadata"))
        yield item

def atomic_export(path, rows, fmt):
    if path.exists():
        raise ValueError("Export already exists; choose a new filename")
    fd, temp = tempfile.mkstemp(prefix=".air-export-", dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            if fmt == "json":
                json.dump(list(rows), f, ensure_ascii=False, indent=2)
                f.write("\n")
            else:
                for row in rows:
                    f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        # Hard link (same directory) creates final name without overwriting.
        os.link(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)

def copy_database(source, dest):
    if source.resolve() == dest.resolve():
        raise ValueError("Choose a different database file")
    if not source.is_file():
        raise ValueError("Backup source does not exist")
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with contextlib.closing(sqlite3.connect(source.as_uri()+"?mode=ro", uri=True)) as src:
            if src.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Source database failed SQLite integrity check")
            tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"jobs","items","reviews","catalogue"}.issubset(tables):
                raise ValueError("Not an AirArchives operator database")
            with contextlib.closing(sqlite3.connect(dest)) as dst:
                src.backup(dst)
    except BaseException:
        dest.unlink(missing_ok=True)
        raise

@contextlib.contextmanager
def run_lock(root):
    path = root / ".var/worker.lock"
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    # A checkout-wide lock stops different state DBs generating into the same paths.
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        raise ValueError("A worker is already running in this checkout") from None
    with os.fdopen(fd, "a"):
        yield

def job_status(conn, job_id=None):
    query = "SELECT * FROM jobs" + (" WHERE id=?" if job_id else "") + " ORDER BY id DESC"
    jobs = [dict(r) for r in conn.execute(query, (job_id,) if job_id else ())]
    for job in jobs:
        job["options"] = json.loads(job["options"])
        job["items"] = dict(conn.execute("SELECT status,count(*) FROM items WHERE job_id=? GROUP BY status", (job["id"],)).fetchall())
    if job_id and not jobs:
        raise ValueError("Unknown job")
    return jobs

def enqueue(conn, args, root):
    if args.kind == "enrichment":
        _, _, _, items = inventory(root)
        ready = [row["id"] for row in items if row["state"] == "ready"]
        if args.record:
            if any(rid not in ready for rid in args.record):
                raise ValueError("Specific enrichment IDs must be in the ready queue")
            ready = list(dict.fromkeys(args.record))
        ids = ready if args.limit == 0 else ready[:args.limit]
    elif args.kind in ("ghalib-import", "dictionary-import"):
        if args.record:
            raise ValueError("--record only applies to poetry enrichment")
        ids = [args.kind]
    if not ids:
        raise ValueError("Nothing to enqueue")
    with conn:
        job = conn.execute("INSERT INTO jobs (kind,status,options,created_at,updated_at) VALUES (?,?,?,?,?)",
                           (args.kind, "queued", json.dumps({"limit": args.limit}), now(), now())).lastrowid
        conn.executemany("INSERT INTO items (job_id,item_id,position,status) VALUES (?,?,?,?)",
                         ((job, rid, i, "pending") for i,rid in enumerate(ids)))
    return job_status(conn, job)[0]

def control(conn, job, action):
    allowed = {"pause": ("queued","running"), "resume": ("paused",),
               "cancel": ("queued","running","paused"), "retry": ("completed_with_errors",)}
    dest = {"pause":"paused","resume":"queued","cancel":"cancelled","retry":"queued"}[action]
    with conn:
        row = conn.execute("SELECT status FROM jobs WHERE id=?", (job,)).fetchone()
        if not row or row["status"] not in allowed[action]:
            raise ValueError("Job does not permit that transition")
        conn.execute("UPDATE jobs SET status=?,updated_at=? WHERE id=?", (dest,now(),job))
        if action == "retry":
            conn.execute("UPDATE items SET status='pending',error=NULL WHERE job_id=? AND status='failed'", (job,))
    return job_status(conn, job)[0]

def worker_setup(allow_network):
    model = os.getenv("AIR_POETRY_MODEL", "")
    endpoint = os.getenv("AIR_POETRY_ENDPOINT", "http://127.0.0.1:11434/v1")
    if not model:
        raise ValueError("Set AIR_POETRY_MODEL; no model is assumed or invoked automatically")
    u = urlsplit(endpoint)
    local = u.hostname in {"localhost","127.0.0.1","::1"}
    if u.query or u.fragment or u.username or u.password:
        raise ValueError("Model endpoint must not contain credentials, query or fragment")
    if not ((u.scheme == "http" and local) or valid_https(endpoint)):
        raise ValueError("Model endpoint must be HTTPS or local HTTP")
    if not local and not allow_network:
        raise ValueError("Off-device model execution requires --allow-network and an approved endpoint")
    return model, endpoint, os.getenv("AIR_POETRY_API_KEY","")

def run_job(conn, args, root):
    with run_lock(root):
        job = job_status(conn,args.job)[0]
        if job["status"] not in {"queued","running"}:
            raise ValueError("Only a queued or interrupted running job can start")
        kind = job["kind"]
        model = worker_setup(args.allow_network) if kind=="enrichment" else None
        if kind!="enrichment" and not args.allow_network:
            raise ValueError("Source imports require explicit --allow-network")
        with conn:
            # A crash can leave one item running. Reset it to its checkpoint boundary.
            conn.execute("UPDATE items SET status='pending' WHERE job_id=? AND status='running'",(args.job,))
            conn.execute("UPDATE jobs SET status='running',updated_at=? WHERE id=? AND status IN ('queued','running')",(now(),args.job))
        count = 0
        inv = inventory(root) if model else None
        for row in list(conn.execute("SELECT item_id FROM items WHERE job_id=? AND status='pending' ORDER BY position",(args.job,))):
            if args.max_items and count >= args.max_items:
                break
            rid=row["item_id"]
            with conn:
                cur = conn.execute("""UPDATE items SET status='running',attempts=attempts+1
                    WHERE job_id=? AND item_id=? AND status='pending'
                    AND EXISTS(SELECT 1 FROM jobs WHERE id=? AND status='running')""",(args.job,rid,args.job))
                if not cur.rowcount:
                    break
            count += 1
            error = None
            try:
                if model:
                    records, overlays, *_ = inv
                    existing = overlays.get(rid)
                    if existing:
                        poetry.validate(records[rid],existing)
                        result = "skipped"
                    else:
                        annotated = poetry.enrich(records[rid],*model)
                        poetry.validate(records[rid],annotated)
                        file = root / "data/poetry/annotations" / ("auto-"+rid+".json")
                        if file.exists():
                            raise FileExistsError("Annotation added meanwhile")
                        poetry.dump(file,[annotated])
                        result = "done"
                else:
                    name = {"ghalib-import":"import_ghalib.py","dictionary-import":"import_open_dictionary.py"}[kind]
                    subprocess.run([sys.executable,str(root/"scripts"/name)], cwd=root,check=True,timeout=1200,
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    result = "done"
            except Exception as exc:
                # Avoid storing/logging URLs, provider payloads or credentials from arbitrary exceptions.
                result, error = "failed", type(exc).__name__
                if isinstance(exc, urllib.error.HTTPError):
                    error += f" status={exc.code}"
                if isinstance(exc, subprocess.CalledProcessError):
                    error += f" exit={exc.returncode}"
            with conn:
                conn.execute("UPDATE items SET status=?,error=? WHERE job_id=? AND item_id=?",(result,error,args.job,rid))
                conn.execute("UPDATE jobs SET updated_at=? WHERE id=?",(now(),args.job))
            if args.delay:
                time.sleep(args.delay)
        with conn:
            current=job_status(conn,args.job)[0]
            if current["status"]=="running":
                items=current["items"]
                result="queued" if items.get("pending") else ("completed_with_errors" if items.get("failed") else "completed")
                conn.execute("UPDATE jobs SET status=?,updated_at=? WHERE id=? AND status='running'",(result,now(),args.job))
    return job_status(conn,args.job)[0]

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=ROOT/".var/state.sqlite")
    sub=parser.add_subparsers(dest="cmd",required=True)
    sub.add_parser("validate",help="Check sources, data, duplicate IDs and annotations offline")
    sub.add_parser("dashboard",help="Show collection, editorial and job measurements")
    sub.add_parser("sync",help="Build a normalized portable catalogue from this checkout")
    queue=sub.add_parser("queue",help="Show outstanding editorial/enrichment work")
    queue.add_argument("--filter",choices=["ready","markup_review","partial_annotation","structurally_complete"])
    queue.add_argument("--limit",type=int,default=20)
    add=sub.add_parser("enqueue")
    add.add_argument("kind",choices=["enrichment","ghalib-import","dictionary-import"])
    add.add_argument("--record",action="append")
    add.add_argument("--limit",type=int,default=10,help="Maximum works; 0 selects all eligible works")
    run=sub.add_parser("run")
    run.add_argument("job",type=int)
    run.add_argument("--max-items",type=int,default=10,help="Checkpoint after N attempts; 0 runs all remaining")
    run.add_argument("--allow-network",action="store_true",help="Allow source import or approved nonlocal model connection")
    run.add_argument("--delay",type=float,default=1,help="Seconds between work attempts (default 1)")
    jobs=sub.add_parser("jobs");jobs.add_argument("job",nargs="?",type=int)
    for action in ("pause","resume","cancel","retry","failures"):
        a=sub.add_parser(action);a.add_argument("job",type=int)
    reviews=sub.add_parser("reviews",help="List current review decisions and notes; stale digest decisions are retained separately")
    reviews.add_argument("--all-versions",action="store_true")
    review=sub.add_parser("review")
    review.add_argument("record_id")
    review.add_argument("state_name",choices=["checked","needs_correction"])
    review.add_argument("--note",required=True)
    export=sub.add_parser("export")
    export.add_argument("dest",type=Path);export.add_argument("--format",choices=["json","jsonl"],default="jsonl")
    for action in ("backup","restore"):
        p=sub.add_parser(action);p.add_argument("file",type=Path)
    args=parser.parse_args(argv)
    args.state=args.state.absolute()
    delay=getattr(args,"delay",0)
    if (getattr(args,"limit",0)<0 or getattr(args,"max_items",0)<0 or delay<0 or not math.isfinite(delay)):
        parser.error("Limits and delay must be nonnegative")
    try:
        if args.cmd in ("backup","restore"):
            if args.cmd=="backup":
                dest=args.file.absolute()
                copy_database(args.state,dest)
            else:
                dest=args.state
                copy_database(args.file.absolute(),dest)
            out({"status":"ok","file":str(dest)})
            return
        with contextlib.closing(db_open(args.state)) as conn:
            cmd=args.cmd
            if cmd in ("dashboard","queue","sync","validate"):
                inv=inventory(ROOT)
                _,_,counts,items=inv
                rows=validate_catalogue(inv,ROOT)
                reviewed={(x["record_id"],x["annotation_sha"]):x["state"] for x in conn.execute("SELECT * FROM reviews")}
                present_reviews=dict(Counter(reviewed[(x["id"],x["hash"])] for x in items if (x["id"],x["hash"]) in reviewed))
                total={"poetry_states":counts,"catalogue":dict(Counter(x["kind"] for x in rows)),
                       "contextual_words":sum(x["words"] for x in items),"local_review_decisions":present_reviews}
                if cmd=="queue":
                    selected=[x for x in items if (x["state"]==args.filter if args.filter else x["state"]!="structurally_complete")]
                    out({"counts":counts,"items": selected[:args.limit] if args.limit else selected})
                elif cmd=="sync":
                    sync(conn,rows);out(total)
                elif cmd=="validate":
                    bad=[x for x in items if x["state"]=="partial_annotation"]
                    out({**total,"partial_annotation_records":bad})
                    if bad:raise SystemExit(1)
                else:out({**total,"jobs":job_status(conn)})
            elif cmd=="jobs":
                out(job_status(conn,args.job))
            elif cmd=="enqueue":
                out(enqueue(conn,args,ROOT))
            elif cmd=="run":
                result=run_job(conn,args,ROOT)
                out(result)
                if result["status"]=="completed_with_errors":raise SystemExit(1)
            elif cmd in {"pause","resume","cancel","retry"}:
                out(control(conn,args.job,cmd))
            elif cmd=="failures":
                job_status(conn,args.job)
                out([dict(r) for r in conn.execute("SELECT item_id,attempts,error FROM items WHERE job_id=? AND status='failed' ORDER BY position",(args.job,))])
            elif cmd=="reviews":
                _,overlays,*_=inventory(ROOT)
                hashes={rid:digest(a) for rid,a in overlays.items()}
                entries=[]
                for row in conn.execute("SELECT * FROM reviews ORDER BY updated_at DESC,record_id"):
                    item=dict(row)
                    item["current"]=hashes.get(item["record_id"])==item["annotation_sha"]
                    if item["current"] or args.all_versions:entries.append(item)
                out(entries)
            elif cmd=="review":
                _,overlays,*_=inventory(ROOT)
                entry=overlays.get(args.record_id)
                if not entry:
                    raise ValueError("No current annotation exists for this record")
                note=args.note.strip()
                if not note:
                    raise ValueError("Review note must not be blank")
                with conn:
                    conn.execute("INSERT OR REPLACE INTO reviews VALUES (?,?,?,?,?)",
                                 (args.record_id,digest(entry),args.state_name,note,now()))
                out({"id":args.record_id,"annotation_sha":digest(entry),"state":args.state_name})
            elif cmd=="export":
                if not conn.execute("SELECT EXISTS(SELECT 1 FROM catalogue)").fetchone()[0]:
                    raise ValueError("No catalogue in state; run sync first")
                atomic_export(args.dest,list(export_rows(conn)),args.format)
                out({"file":str(args.dest),"format":args.format})
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        print("AirArchives operator:",exc,file=sys.stderr)
        raise SystemExit(2) from None

if __name__=="__main__":
    main()
