#!/usr/bin/env python3
"""Import open Wiktionary lexical candidates for the actual poetry vocabulary.
Keep the licensed derivative separate from AirArchives editorial glosses.
"""
import hashlib,json,urllib.request,urllib.parse,unicodedata,argparse
from collections import Counter,defaultdict
from pathlib import Path
from datetime import datetime,timezone
from import_ghalib import norm,tokenize,dump
from poetry_source import recover_blocks
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/poetry"
URL="https://kaikki.org/dictionary/Urdu/kaikki.org-dictionary-Urdu.jsonl"
LICENSE="CC BY-SA 4.0"
def clean(s):return " ".join(str(s).split())
def add(lst,value):
    if isinstance(value,str) and clean(value) and clean(value) not in lst:lst.append(clean(value))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--input",type=Path);args=ap.parse_args()
    index=json.loads((DATA/"generated/index.json").read_text())
    freq=Counter()
    for x in index:
        r=json.loads((DATA/"generated"/x["file"]).read_text())
        for b in recover_blocks(r):
            for stanza in b.get("stanzas",[]):
                for line in stanza:freq.update(norm(w) for w in tokenize(line))
    entries={};sha=hashlib.sha256();count=0
    req=urllib.request.Request(URL,headers={"User-Agent":"AirArchives/1.0 (https://github.com/akggautamasar/AirxArchives)"})
    with (args.input.open("rb") if args.input else urllib.request.urlopen(req,timeout=120)) as stream:
        for raw in stream:
            sha.update(raw)
            if not raw.strip():continue
            d=json.loads(raw)
            if d.get("lang_code")!="ur":continue
            word=d.get("word","");key=norm(word)
            if key not in freq:continue
            item=entries.setdefault(key,{"headwords":[],"english_senses":[],"devanagari":[],"roman":[],"parts_of_speech":[],"source_pages":[]})
            add(item["headwords"],word);add(item["source_pages"],"https://en.wiktionary.org/wiki/"+urllib.parse.quote(word)+"#Urdu")
            add(item["parts_of_speech"],d.get("pos"))
            for sense in d.get("senses",[]):
                if "no-gloss" not in sense.get("tags",[]):
                    for g in sense.get("glosses",[]):add(item["english_senses"],g)
            for f in d.get("forms",[]):
                tags=f.get("tags",[]);form=f.get("form","")
                if "romanization" in tags:add(item["roman"],form)
                if ("Hindi" in tags or "hindi" in tags or any("\u0900"<=c<="\u097f" for c in form)) and any("\u0900"<=c<="\u097f" for c in form):add(item["devanagari"],form)
            count+=1
    entries={k:v for k,v in entries.items() if v["english_senses"]}
    if not entries:raise SystemExit("No matching dictionary entries; refusing empty import")
    out={"source":URL,"license":LICENSE,"attribution":"English Wiktionary contributors; extracted by Kaikki/wiktextract (Tatu Ylonen). Selected and normalized for AirArchives; not contextual annotations.","sha256":sha.hexdigest(),"retrieved_utc":datetime.now(timezone.utc).isoformat(),"entries":entries}
    seed=json.loads((DATA/"dictionary/seed.json").read_text())
    report={"source_records":len(index),"word_occurrences":sum(freq.values()),"distinct_normalized_words":len(freq),"dictionary_entries":len(entries),"source_rows_matched":count,"english_candidate_occurrences":sum(n for w,n in freq.items() if w in entries or w in seed),"seed_candidate_occurrences":sum(n for w,n in freq.items() if w in seed),"devanagari_candidate_occurrences":sum(n for w,n in freq.items() if entries.get(w,{}).get("devanagari")),"roman_candidate_occurrences":sum(n for w,n in freq.items() if entries.get(w,{}).get("roman"))}
    dump(DATA/"dictionary/wiktionary-candidates.json",out)
    dump(DATA/"dictionary/lexical-coverage.json",report)
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
