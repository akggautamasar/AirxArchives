"""Read approved Oracle exports, never drafts. Static build integration."""
import html, json, re
from pathlib import Path
from urllib.parse import urlsplit

def esc(v):
    return html.escape(str(v or ""),quote=True)
def validate(row):
    rid=row.get("id","")
    if not isinstance(rid,str) or not re.fullmatch(r"[a-f0-9]{64}",rid): raise ValueError("Invalid ingestion record ID")
    if row.get("review_status")!="approved" or row.get("publication_hold") or row.get("rights") not in ("licensed","public-domain","original"):
        raise ValueError("Non-public record in release")
    if any(k in row for k in ("ai_draft","rights_evidence","draft_glossary","word_references")): raise ValueError("Private fields in release")
    u=urlsplit(row.get("source_url",""))
    if u.scheme!="https" or u.hostname not in ("www.rekhta.org","rekhta.org") or u.username or u.password or not re.fullmatch(r"/(?:ghazals|nazms|couplets)/[^/]+/?",u.path):
        raise ValueError("Verified original work link required")
    for k in ("poet","title","text","attribution"):
        if not isinstance(row.get(k),str) or not row[k].strip(): raise ValueError("Missing "+k)
    a=row.get("approved_annotations")
    if a and a.get("status")!="reviewed": raise ValueError("Unreviewed annotations")
    return row

def load(path):
    if not path.exists(): return []
    out=[];ids=set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        row=validate(json.loads(line))
        if row["id"] in ids: raise ValueError("Duplicate release ID")
        ids.add(row["id"]);out.append(row)
    return out

def render(root,write,page):
    records=load(root/"data/poetry/ingested-approved.jsonl")
    cards=[]
    for row in records:
        rid=row["id"];url="/poetry/archive/"+rid+"/"
        title=row["title"];poet=row["poet"]
        a=row.get("approved_annotations") or {}
        hi=row.get("hindi") or "\n".join(x["hindi"] for x in a.get("lines",[]))
        rom=row.get("hinglish") or "\n".join(x["roman"] for x in a.get("lines",[]))
        ur=row.get("urdu") or ""
        # Attach exact word offsets only when Hindi is the reviewed model's source.
        source=hi.splitlines()
        nonempty=[x for x in source if x.strip()]
        byline={}
        if a.get("source_language")=="hindi" and row.get("hindi")==hi:
            import hashlib
            if hashlib.sha256(hi.encode()).hexdigest()==a.get("source_sha256"):
                for m in a.get("meanings",[]):
                    if m.get("hindi"): byline.setdefault(m.get("verse"),[]).append(m)
        def hindi_line(line,i):
            chunks=[];end=0
            for m in sorted(byline.get(i,[]),key=lambda x:x["start"]):
                start,stop=m["start"],m["end"]
                if not (end<=start<stop<=len(line)) or line[start:stop]!=m.get("word"): continue
                chunks.append(esc(line[end:start]))
                chunks.append('<button type="button" class="word" aria-expanded="false" data-hi="'+esc(m["hindi"])+'" data-roman="">'+esc(line[start:stop])+'</button>')
                end=stop
            chunks.append(esc(line[end:]))
            return '<p class="verse-line">'+''.join(chunks)+'</p>'
        body='<h1>'+esc(title)+'</h1><p>'+esc(poet)+'</p><article class="poetry-reader">'
        if hi:
            body+=''.join(hindi_line(line,i) for i,line in enumerate(nonempty))
            if not row.get("hindi"): body+='<p class="muted">समीक्षित हिंदी लिप्यंतरण</p>'
        elif rom: body+='<pre>'+esc(rom)+'</pre><p>हिंदी पाठ उपलब्ध नहीं है।</p>'
        elif ur: body+='<pre dir="rtl">'+esc(ur)+'</pre><p>हिंदी पाठ उपलब्ध नहीं है।</p>'
        body+='</article>'
        if rom: body+='<details><summary>Roman Urdu</summary><pre>'+esc(rom)+'</pre></details>'
        if ur: body+='<details><summary>मूल उर्दू</summary><pre dir="rtl">'+esc(ur)+'</pre></details>'
        english=row.get("english") or "\n".join(x["english"] for x in a.get("lines",[]))
        if english:
            credit=row.get("translator_credit") if row.get("english") else a.get("credit")
            if credit: body+='<details><summary>English translation</summary><p>'+esc(credit)+'</p><pre>'+esc(english)+'</pre></details>'
        if a.get("lines"):
            body+='<h2>सरल हिंदी भावार्थ</h2>'+''.join('<article><p>'+esc(x["hindi"])+'</p><p>'+esc(x["explanation_hi"])+'</p></article>' for x in a["lines"])
            body+='<p class="muted">'+esc(a.get("credit"))+'</p>'
        meanings=[m for m in row.get("meanings",[]) if m.get("review_status")=="approved" and m.get("hindi")]
        if a.get("meanings"): meanings+= [m for m in a["meanings"] if m.get("hindi")]
        if meanings:
            body+='<details><summary>शब्दार्थ</summary><dl>'+''.join('<dt>'+esc(m.get("word"))+'</dt><dd>'+esc(m.get("hindi"))+'</dd>' for m in meanings)+'</dl></details>'
        if byline: body+='<aside id="meaning" class="meaning" hidden><button id="close-meaning" type="button">×</button><h2 id="surface"></h2><p id="word-spelling"></p><p id="meaning-hi"></p></aside>'
        body+='<p>'+esc(row["attribution"])+' · <a href="'+esc(row["source_url"])+'">मूल रचना का स्रोत</a></p><p><a href="/poetry/archive/">सभी आयातित रचनाएँ</a></p>'
        write("poetry/archive/"+rid+"/index.html",page(title,body))
        cards.append('<article class="card" data-search="'+esc(" ".join([title,poet,hi,rom,ur]))+'"><a href="'+url+'">'+esc(title)+'</a><p>'+esc(poet)+'</p></article>')
    body='<h1>विस्तारित कविता संग्रह</h1><p>'+str(len(records))+' समीक्षित रचनाएँ। केवल प्रकाशन के लिए स्वीकृत आयात।</p><label>खोजें <input id="query" type="search"></label><p id="results"></p><div class="grid">'+''.join(cards)+'</div>'
    if not records: body+='<p>समीक्षित आयात अभी प्रकाशित नहीं किए गए हैं।</p>'
    write("poetry/archive/index.html",page("विस्तारित कविता संग्रह",body))
    return len(records)
