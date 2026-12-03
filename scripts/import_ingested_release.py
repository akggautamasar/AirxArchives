#!/usr/bin/env python3
"""Stage a checksum-verified approved Oracle export for the static reader."""
import argparse, hashlib, json, os, tempfile, zipfile
from pathlib import Path
from ingested_archive import validate
ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/"data/poetry/ingested-approved.jsonl"
def stage(path,target=TARGET):
    with zipfile.ZipFile(path) as z:
        for name in ("manifest.json","poetry.jsonl"):
            if z.namelist().count(name)!=1: raise ValueError("Missing or duplicate "+name)
        if z.getinfo("manifest.json").file_size>100000 or z.getinfo("poetry.jsonl").file_size>250*1024*1024:
            raise ValueError("Release exceeds size limit")
        meta=json.loads(z.read("manifest.json"))
        if meta.get("scope")!="approved only": raise ValueError("Use Download approved ZIP, not private review ZIP")
        raw=z.read("poetry.jsonl")
        if hashlib.sha256(raw).hexdigest()!=meta.get("sha256",{}).get("poetry.jsonl"): raise ValueError("Checksum mismatch")
    rows=[validate(json.loads(l)) for l in raw.splitlines() if l.strip()]
    if not rows: raise ValueError("No reviewed records available")
    if len(rows)!=meta.get("records") or len({r["id"] for r in rows})!=len(rows): raise ValueError("Invalid record count or duplicate IDs")
    target.parent.mkdir(parents=True,exist_ok=True)
    # Preserve existing released IDs. Never silently remove or overwrite a reviewed record.
    existing={}
    if target.exists():
        existing={r["id"]:r for r in [validate(json.loads(l)) for l in target.read_text(encoding="utf-8").splitlines() if l.strip()]}
    for row in rows:
        if row["id"] in existing and existing[row["id"]]!=row: raise ValueError("Existing release differs; review and edit deliberately: "+row["id"])
        existing[row["id"]]=row
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=target.parent,delete=False) as f:
        tmp=Path(f.name)
        for row in sorted(existing.values(),key=lambda x:x["id"]): f.write(json.dumps(row,ensure_ascii=False)+"\n")
    os.replace(tmp,target)
    return len(existing)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("approved_zip")
    p.add_argument("--confirm-publication",action="store_true")
    args=p.parse_args()
    if not args.confirm_publication: raise SystemExit("Review rights and content before staging for public deployment")
    print("Staged reviewed records:",stage(args.approved_zip))
