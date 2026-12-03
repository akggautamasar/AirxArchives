#!/usr/bin/env python3
"""Emit a single transactional PostgreSQL catalogue replacement from the static build."""
import argparse
import json
from pathlib import Path

def generate(directory):
    files=("search.json","graph.json","manifest.json")
    values=[]
    for name in files:
        data=json.loads((directory/name).read_text(encoding="utf-8"))
        encoded=json.dumps(data,ensure_ascii=False,separators=(",",":")).encode().hex()
        values.append("convert_from(decode('"+encoded+"','hex'),'UTF8')::jsonb")
    return "SELECT archive.replace_catalogue("+",".join(values)+");\n"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dist",type=Path,default=Path("dist/discovery"))
    args=p.parse_args()
    print(generate(args.dist),end="")
