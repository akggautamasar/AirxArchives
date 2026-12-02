#!/usr/bin/env python3
"""Rebuild the pinned CC0 edition; preserve exact source and report unresolved annotations."""
import argparse, hashlib, json, re, subprocess, tempfile, unicodedata
from pathlib import Path
from urllib.parse import quote
DATA=Path(__file__).resolve().parents[1]/"data/poetry"
FORMS={"غزل":"ghazal","رباعی":"rubai","قصیدہ":"qasida","مثنوی":"masnavi","قطعہ":"qata","خمسہ":"mukhammmas","مرثیہ":"marsiya","سلام":"salam","سہرا":"sehra","شعر":"couplet","نظم":"nazm"}
def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)
def norm(s):
    return "".join(c for c in unicodedata.normalize("NFC",s).translate(str.maketrans({"ي":"ی","ك":"ک","ـ":""})) if not unicodedata.combining(c))
def tokenize(line):
    # Preserve Urdu combining marks, exclude punctuation.
    chunks=[]; word=""
    for c in line:
        if unicodedata.category(c)[0] in "LMN" or c=="\u200c": word+=c
        elif word:
            chunks.append(word); word=""
    if word: chunks.append(word)
    return chunks
def parse(raw):
    blocks=[]
    for m in re.finditer(r"◊("+"|".join(FORMS)+r")\{",raw):
        start=m.end(); depth=1; end=start
        while end<len(raw) and depth:
            depth+=(raw[end]=="{")-(raw[end]=="}");end+=1
        if depth: continue
        body=raw[start:end-1]
        if any(c in body for c in "◊{}"):
            blocks.append({"type":FORMS[m.group(1)],"status":"needs_markup_review","raw_block":body})
        else:
            groups=[[s.strip() for s in g.splitlines() if s.strip()] for g in re.split(r"\n\s*\n",body.strip()) if g.strip()]
            blocks.append({"type":FORMS[m.group(1)],"status":"parsed_unreviewed","stanzas":groups})
    return blocks
def run(source,cat):
    glossary=json.loads((DATA/"dictionary/seed.json").read_text(encoding="utf-8"))
    index=[]; unknown={}; total=covered=markup=0; missing=[]
    for item in cat["entries"]:
        p=source/item["path"]
        if not p.is_file(): missing.append(item["path"]);continue
        b=p.read_bytes()
        sha=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
        if sha!=item["sha"]: raise ValueError("Source blob mismatch: "+item["path"])
        raw=b.decode("utf-8"); blocks=parse(raw); id="ghalib-"+sha[:16]
        record={"id":id,"author_id":"mirza-ghalib","type":item["kind"],"title_ur":(re.search(r'define-meta title "([^"]+)"',raw) or [None,p.stem])[1],"source_path":item["path"],"source_blob_sha":sha,"source_commit":cat["source_commit"],"source_url":"https://github.com/saadatm/ghalib/blob/"+cat["source_commit"]+"/"+quote(item["path"]),"rights":"CC0-1.0","raw_pollen":raw,"blocks":blocks,"translation_hi":None,"translation_en":None,"transliteration_hi":None,"transliteration_roman":None,"interpretation":None,"review_status":"annotations_pending"}
        if not blocks or any(x["status"]!="parsed_unreviewed" for x in blocks): markup+=1
        for block in blocks:
            if "stanzas" not in block:continue
            block["word_annotations"]=[]
            for i,stanza in enumerate(block["stanzas"]):
                for j,line in enumerate(stanza):
                    for k,word in enumerate(tokenize(line)):
                        key=norm(word);g=glossary.get(key);total+=1
                        if g:covered+=1
                        else:unknown[key]=unknown.get(key,0)+1
                        block["word_annotations"].append({"stanza":i,"line":j,"token":k,"surface":word,"dictionary_candidates":g,"contextual_hi":None,"contextual_en":None,"status":"dictionary_candidate" if g else "needs_meaning"})
        dump(DATA/"generated/ghalib"/(id+".json"),record)
        index.append({"id":id,"path":item["path"],"file":"ghalib/"+id+".json","type":item["kind"]})
    dump(DATA/"generated/index.json",index)
    dump(DATA/"generated/coverage.json",{"catalogue_entries":len(cat["entries"]),"imported_source_paths":len(index),"unique_blobs":len(set(x["id"] for x in index)),"missing":missing,"markup_review_paths":markup,"parsed_tokens":total,"dictionary_candidate_tokens":covered,"contextual_meanings_completed_by_importer":0,"unresolved_vocabulary":sorted(unknown.items(),key=lambda x:(-x[1],x[0]))})
    if missing:raise SystemExit("Missing source paths; inspect coverage report.")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path);args=ap.parse_args()
    cat=json.loads((DATA/"catalogs/ghalib-cc0.json").read_text(encoding="utf-8"))
    if args.source:run(args.source,cat)
    else:
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/"source"
            subprocess.run(["git","clone","--quiet","https://github.com/saadatm/ghalib.git",str(source)],check=True)
            subprocess.run(["git","-C",str(source),"checkout","--quiet","--detach",cat["source_commit"]],check=True)
            run(source,cat)
if __name__=="__main__":main()
