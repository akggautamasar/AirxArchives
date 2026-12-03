#!/usr/bin/env python3
"""Build the read-only AirArchives website from checked-in source records."""
import html
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
from hindi_reader import interactive_line, word_button

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/poetry"
OUT = ROOT / "dist"
SECTIONS = ["Poetry & Literature", "Great Quotations", "Psychology", "Philosophy", "Logical Fallacies", "Mental Models", "Cognitive Biases", "Great Thinkers", "Books & Essays", "Thought Experiments", "Life & Wisdom", "Historical Ideas", "Human Behaviour", "Paradoxes", "Relationships", "Intellectual Concepts", "Schools of Thought", "Socratic Questions"]
CSS = """
:root{color-scheme:light;--paper:#f7f4ec;--ink:#262d2a;--muted:#59665d;--line:#d8ddd1;--card:#fffdf8;--accent:#215f50}
[data-theme=dark]{color-scheme:dark;--paper:#141b19;--ink:#e8eee9;--muted:#b4c2b9;--line:#3c4b44;--card:#1c2622;--accent:#a6d8c4}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.7 system-ui,sans-serif}header,main,footer{max-width:1050px;margin:auto;padding:24px}header{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border-bottom:1px solid var(--line)}a{color:var(--accent)}header a{font-weight:700;text-decoration:none}.brand{font-family:Georgia,serif;font-size:27px}nav{display:flex;gap:16px;flex-wrap:wrap}h1,h2,h3{line-height:1.3}h1{font:clamp(32px,6vw,58px)/1.1 Georgia,serif;margin:20px 0}h2{font:28px Georgia,serif}.muted,small{color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:12px}.card,article,aside{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px}.card a{text-decoration:none;font-weight:700}.card p{margin:5px 0}.stat{font-size:30px;font-weight:700}.row{display:flex;gap:12px;flex-wrap:wrap;align-items:center}input,select,button{font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:9px 12px}input{width:min(100%,520px)}button{cursor:pointer}button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid var(--accent);outline-offset:2px}.urdu{font-family:"Noto Nastaliq Urdu","Noto Naskh Arabic",serif;line-height:2.5;font-size:clamp(24px,4vw,36px);text-align:center;direction:rtl}.word{font:inherit;line-height:inherit;padding:0 3px;border:0;border-bottom:1px dotted var(--accent);background:transparent}.word[data-level=none]{border-color:var(--line)}.word:hover{background:var(--paper)}.stanza{padding:12px 0;border-bottom:1px solid var(--line)}.translation{text-align:center;margin:0 0 8px}.meaning{position:sticky;bottom:0;box-shadow:0 -4px 22px #0002;z-index:3;max-height:36vh;overflow:auto}.meaning h3{margin:0}.notice{border-left:4px solid var(--accent);padding:10px 14px;background:var(--card)}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}footer{border-top:1px solid var(--line);text-align:center;margin-top:36px}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:9px;border-bottom:1px solid var(--line)}[hidden]{display:none!important}@media(max-width:540px){header,main,footer{padding:15px}.card,article,aside{padding:13px}}

.feature{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:24px 0}.feature>div{padding:24px;border-radius:18px;background:var(--card);border:1px solid var(--line)}.primary{display:inline-block;background:var(--accent);color:var(--paper);border-radius:10px;padding:10px 18px;text-decoration:none;margin-right:12px}.card:hover{border-color:var(--accent)}textarea{width:100%;background:var(--card);color:var(--ink);font:inherit;border:1px solid var(--line);border-radius:8px;padding:10px}blockquote{background:var(--card);border-left:4px solid var(--accent);margin:16px 0;padding:20px;font:24px/1.5 Georgia,serif}header{position:sticky;top:0;z-index:4;background:var(--paper)}@media(max-width:540px){header{position:static}nav{gap:9px;font-size:14px}}
.table-scroll{overflow-x:auto}
.poetry-reader{padding:clamp(12px,4vw,32px);text-align:center}
.poetry-heading{font-size:clamp(28px,5.5vw,47px);line-height:1.32}
.verse-line{font:500 clamp(19px,4.5vw,28px)/2.05 "Noto Serif Devanagari","Noto Sans Devanagari",system-ui,sans-serif;margin:0;overflow-wrap:anywhere}
.poetry-reader .stanza:last-child{border:0}.poetry-reader .stanza{padding:15px 0}
.verse-line .word{padding:0 1px;white-space:normal;max-width:100%}
.word[data-common=true]{border-bottom-color:transparent}
.word[aria-expanded=true],.word:focus-visible,.word:hover{background:color-mix(in srgb,var(--accent) 15%,var(--card));border-bottom-color:var(--accent)}
.meaning{position:fixed;max-width:min(340px,calc(100vw - 24px));width:max-content;min-width:min(230px,calc(100vw - 24px));bottom:auto;z-index:10;border:1px solid var(--accent);box-shadow:0 12px 36px #0004;max-height:55vh;overscroll-behavior:contain}
.meaning h2{font:700 1.5rem/1.3 system-ui,sans-serif;margin:0}.meaning p{margin:3px 0;overflow-wrap:anywhere}
.meaning #word-spelling{color:var(--muted);margin-bottom:10px}
.meaning #close-meaning{float:right;margin:0 0 5px 12px;min-height:44px;min-width:44px;padding:5px}
.vocabulary .word{min-height:44px;padding:4px 8px}.reader-intro{margin:0 0 12px}.poetry-card-title{font-size:1.22rem;line-height:1.55;overflow-wrap:anywhere}
@media(max-width:640px){.meaning{inset:auto 0 0!important;width:100%;max-width:none;border-radius:16px 16px 0 0;padding:16px 16px max(16px,env(safe-area-inset-bottom));max-height:42vh}.verse-line .word{min-height:42px}.poetry-catalog select{max-width:min(80vw,360px)}}

"""
JS = """
const $=s=>document.querySelector(s);
try{document.documentElement.dataset.theme=localStorage.getItem('air-theme')||'light'}catch(e){}
$('#theme').addEventListener('click',()=>{let t=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=t;try{localStorage.setItem('air-theme',t)}catch(e){}});
function norm(s){return s.normalize('NFKC').replace(/[\\u064b-\\u065f\\u0670\\u0640]/g,'').toLowerCase().trim()}
const q=$('#query'),kind=$('#kind'),status=$('#status'),items=[...document.querySelectorAll('[data-search]')];
function filter(){let n=0;for(const el of items){let ok=(!q||norm(el.dataset.search).includes(norm(q.value)))&&(!kind||!kind.value||el.dataset.kind===kind.value)&&(!status||!status.value||el.dataset.status===status.value);el.hidden=!ok;if(ok)n++}if($('#results'))$('#results').textContent=n+(document.documentElement.lang==='hi'?' रचनाएँ':' results')}
if(q){q.addEventListener('input',filter);if(kind)kind.addEventListener('change',filter);if(status)status.addEventListener('change',filter);filter()}
const meaning=$('#meaning');
if(meaning){
  let active=null;
  const close=restore=>{
    if(!active)return;
    const button=active;
    active.setAttribute('aria-expanded','false');
    active=null;
    meaning.hidden=true;
    if(restore)button.focus({preventScroll:true});
  };
  const place=()=>{
    if(!active || window.matchMedia('(max-width: 640px)').matches)return;
    const r=active.getBoundingClientRect(), w=meaning.offsetWidth, h=meaning.offsetHeight;
    meaning.style.left=Math.max(12,Math.min(r.left,innerWidth-w-12))+'px';
    const y=r.bottom+h+12<innerHeight?r.bottom+8:r.top-h-8;
    meaning.style.top=Math.max(12,Math.min(y,innerHeight-h-12))+'px';
  };
  document.addEventListener('click',e=>{
    const w=e.target.closest('.word');
    if(!w){if(!meaning.contains(e.target))close(false);return}
    if(w===active){close(true);return}
    close(false);
    active=w;
    w.setAttribute('aria-expanded','true');
    $('#surface').textContent=w.textContent;
    $('#word-spelling').textContent=w.dataset.roman;
    $('#meaning-hi').textContent=w.dataset.hi;
    meaning.hidden=false;
    place();
    $('#close-meaning').focus({preventScroll:true});
  });
  $('#close-meaning').addEventListener('click',()=>close(true));
  document.addEventListener('keydown',e=>{if(e.key==='Escape' && active)close(true)});
  window.addEventListener('resize',place);
  window.addEventListener('scroll',place,{passive:true});
}
if($('#random'))$('#random').addEventListener('click',()=>{const a=items.filter(x=>!x.hidden).map(x=>x.querySelector('a')).filter(Boolean);if(a.length)location.href=a[Math.floor(Math.random()*a.length)].href});

function getLocal(k){try{return JSON.parse(localStorage.getItem(k)||'{}')}catch(e){return {}}}
function setLocal(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true}catch(e){return false}}
const save=$('#save-entry'),note=$('#private-note'),key=location.pathname;
if(save){const sync=()=>save.textContent=getLocal('air-saved')[key]?(save.dataset.remove||'Remove from reading list'):(save.dataset.save||'Save to reading list');sync();save.addEventListener('click',()=>{let v=getLocal('air-saved');if(v[key])delete v[key];else v[key]=save.dataset.title;if(setLocal('air-saved',v))sync();else alert('Local storage unavailable')})}
if(note){note.value=getLocal('air-notes')[key]||'';note.addEventListener('change',()=>{let v=getLocal('air-notes');if(note.value)v[key]=note.value;else delete v[key];if(!setLocal('air-notes',v))alert('Local storage unavailable')})}
const saved=$('#saved-list');if(saved){const v=getLocal('air-saved'),notes=getLocal('air-notes');for(const path of new Set([...Object.keys(v),...Object.keys(notes)])){if(!/^\\/(poetry|ideas|authors)\\/[a-z0-9-]+(?:\\/[a-z0-9-]+)?\\/$/.test(path))continue;const card=document.createElement('article'),a=document.createElement('a'),p=document.createElement('p');a.href=path;a.textContent=v[path]||path;p.textContent=notes[path]||'';card.append(a,p);saved.append(card)}if(!saved.children.length)saved.textContent='No saved entries or notes yet.'}

"""
def esc(v):
    return html.escape(str(v if v is not None else ""), quote=True)
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))
def write(path, content):
    p=OUT/path
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(content,encoding="utf-8")
def page(title,body,lang="en"):
    return '<!doctype html><html lang="'+lang+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(title)+' | AirArchives</title><link rel="stylesheet" href="/assets/site.css"><script src="/assets/site.js" defer></script></head><body><header><a class="brand" href="/">AirArchives</a><nav><a href="/poetry/">Poetry</a><a href="/dictionary/">Dictionary</a><a href="/ideas/">Ideas</a><a href="/authors/">Poets</a><a href="/search/">Search</a><a href="/saved/">Saved</a><button id="theme" type="button">Light / dark</button></nav></header><main>'+body+'</main><footer>Made with ❤️ by Air · An Archive of Human Thought</footer></body></html>'
def poetry_page(title, body):
    page_html=page(title,body,lang="hi").replace(' · An Archive of Human Thought',' · मानव विचारों का संग्रह')
    nav={"Poetry":"कविता","Dictionary":"शब्दकोश","Ideas":"विचार","Poets":"शायर",
         "Search":"खोज","Saved":"सहेजी गई रचनाएँ","Light / dark":"रंग बदलें"}
    for label, devanagari in nav.items():
        page_html=page_html.replace(">"+label+"</",">"+devanagari+"</",1)
    return page_html

def safe_url(v):
    u=urlparse(v or "")
    return v if u.scheme=="https" and u.netloc else ""
def save_controls(title, lang="en"):
    if lang=="hi":
        return '<section class="card"><h2>मेरी पढ़ाई</h2><button id="save-entry" data-title="'+esc(title)+'" data-save="रचना सहेजें" data-remove="सूची से हटाएँ">रचना सहेजें</button><p><label for="private-note">निजी टिप्पणी</label></p><textarea id="private-note" rows="3" placeholder="यह रचना पढ़कर आपको क्या लगा?"></textarea><p><small>यह टिप्पणी सिर्फ़ इसी ब्राउज़र में रहेगी।</small></p></section>'
    return '<section class="card"><h2>Your reading space</h2><button id="save-entry" data-title="'+esc(title)+'">Save to reading list</button><p><label for="private-note">Private reading note</label></p><textarea id="private-note" rows="3" placeholder="What did this make you think about?"></textarea><p><small>Saved only in this browser, not synced.</small></p></section>'

def meaning_panel(note):
    return ('<aside class="meaning" id="meaning" hidden role="region" aria-labelledby="surface">'
            '<button id="close-meaning" type="button" aria-label="अर्थ बंद करें">×</button>'
            '<div aria-live="polite"><h2 id="surface"></h2><p id="word-spelling" lang="hi-Latn"></p>'
            '<p id="meaning-hi"></p><small>'+esc(note)+'</small></div></aside>')

def external_poetry():
    """Curated reading guides; copyrighted poems are never copied into this archive."""
    collection=read(DATA/"collections/ahmad-faraz.json")
    base="/poetry/ahmad-faraz/"
    poet=collection["poet"]
    cards=[]; ids=set(); forms={"ghazal":"ग़ज़ल","nazm":"नज़्म"}; counts=Counter()
    for r in collection["works"]:
        rid=r["id"]
        if rid in ids or not re.fullmatch(r"[a-z0-9-]+",rid):raise ValueError("Invalid reading guide ID")
        ids.add(rid)
        kind=r["kind"]; form=forms[kind]; counts[kind]+=1
        title=r["title"]
        source=safe_url(r["source"])
        parsed=urlparse(source)
        if parsed.netloc!="www.rekhta.org" or not parsed.path.startswith("/"+kind+"s/") or not parsed.path.endswith("-ahmad-faraz-"+kind+"s"):
            raise ValueError("Invalid Faraz source: "+rid)
        words=r["words"]
        if not words or any(len(w)!=3 or not all(isinstance(x,str) and x.strip() for x in w) for w in words):
            raise ValueError("Missing Faraz word guide: "+rid)
        vocab=" ".join(word_button(hi,roman,[meaning]) for hi,roman,meaning in words)
        path=base+rid+"/"
        body=('<p><a href="'+base+'">← '+esc(poet)+' की रचनाएँ</a> · '+form+'</p>'
              '<h1 class="poetry-heading">'+esc(title)+'</h1><p class="muted">'+esc(poet)+'</p>'
              '<article><h2>पढ़ते समय ध्यान दें</h2><p>'+esc(r["note_hi"])+'</p></article>'
              '<section><h2>चुने हुए शब्द</h2><p>हिंदी अर्थ और रोमन उच्चारण के लिए शब्द पर टैप करें।</p>'
              '<p class="row vocabulary">'+vocab+'</p></section>'
              '<p class="notice">यह परिचय और शब्द-सहायता है। पूरी रचना नीचे दिए स्रोत पर पढ़ें।</p>'
              '<p><a class="primary" href="'+esc(source)+'">रेख़्ता पर पूरी रचना पढ़ें ↗</a></p>')
        write(path.strip("/")+"/index.html",poetry_page(title,body+meaning_panel("चुने हुए शब्द का हिंदी अर्थ")+save_controls(title,lang="hi")))
        query=" ".join([poet,"अहमद फराज अहमद फ़राज़ Ahmed Faraz Ahmad Faraz",title,r["roman"],form,r["note_hi"],*[v for w in words for v in w]])
        cards.append('<article class="card" data-search="'+esc(query)+'" data-kind="'+kind+'"><small lang="hi">'+esc(poet)+' · '+form+' · स्रोत-लिंक</small><h3><a class="poetry-card-title" lang="hi" href="'+path+'">'+esc(title)+'</a></h3><p lang="hi">'+esc(r["note_hi"])+'</p></article>')
    links=" · ".join('<a href="'+esc(safe_url(url))+'">'+esc(label)+'</a>' for label,url in collection["catalogues"].items())
    body=('<p><a href="/poetry/">← कविता-संग्रह</a></p><h1>'+esc(poet)+'</h1>'
          '<p class="muted">'+esc(collection["years"])+' · '+str(counts["ghazal"])+' ग़ज़लें · '+str(counts["nazm"])+' नज़्में</p>'
          '<p>'+esc(collection["bio_hi"])+'</p>'
          '<p class="notice">हर प्रविष्टि में सरल हिंदी परिचय, चुने हुए शब्दों के टैप करने योग्य अर्थ और पूरी रचना का स्रोत-लिंक है। मूल कविताएँ यहाँ पुनर्प्रकाशित नहीं हैं।</p>'
          '<p>'+links+'</p><div class="row"><label>खोजें <input id="query" type="search" placeholder="रंजिश, ख़्वाब या ranjish"></label>'
          '<label>रचना का प्रकार <select id="kind"><option value="">सभी</option><option value="ghazal">ग़ज़ल</option><option value="nazm">नज़्म</option></select></label></div>'
          '<p id="results" aria-live="polite"></p><div class="grid">'+''.join(cards)+'</div>')
    write("poetry/ahmad-faraz/index.html",poetry_page(poet,body+save_controls(poet,lang="hi")))
    return cards

def authors():
    people=read(DATA/"author-directory.json")
    cards=[]
    for p in people:
        link="/authors/"+p["id"]+"/"
        local='<p><a href="/poetry/">Explore the local Ghalib collection</a></p>' if p["mode"]=="local_corpus" else '<p class="notice">External catalogue only. Full works have not been imported.</p>'
        if p["id"]=="ahmad-faraz":
            local='<p><a class="primary" lang="hi" href="/poetry/ahmad-faraz/">ग़ज़लें और नज़्में पढ़ें →</a></p>'
        body='<h1>'+esc(p["name"])+'</h1><p class="urdu" lang="ur">'+esc(p["ur"])+'</p><h2 lang="hi">'+esc(p["hi"])+'</h2><p>'+esc(p["years"])+'</p><article>'+esc(p["about"])+'</article>'+local+'<p><a href="'+esc(safe_url(p["source"]))+'">Explore original source catalogue</a></p>'
        write("authors/"+p["id"]+"/index.html",page(p["name"],body+save_controls(p["name"])))
        cards.append('<article class="card" data-search="'+esc(" ".join([p["name"],p["hi"],p["ur"],p["about"]]))+'"><h3><a href="'+link+'">'+esc(p["name"])+'</a></h3><p lang="ur" dir="rtl">'+esc(p["ur"])+'</p><p>'+esc(p["years"])+'</p><small>'+esc(p["mode"].replace("_"," "))+'</small></article>')
    write("authors/index.html",page("Poet directory",'<h1>Poet directory</h1><label>Search <input id="query" type="search"></label><p id="results"></p><div class="grid">'+''.join(cards)+'</div>'))
    return cards

def knowledge_sections():
    records=read(ROOT/"data/knowledge/entries.json")
    ids=set();counts=Counter();cards=[]
    for r in records:
        if r["id"] in ids or not re.fullmatch(r"[a-z0-9-]+",r["id"]):raise ValueError("Invalid knowledge record ID")
        if not 2<=r["section"]<=len(SECTIONS):raise ValueError("Invalid section")
        ids.add(r["id"])
        counts[r["section"]]+=1
        name=SECTIONS[r["section"]-1]
        link="/ideas/"+r["id"]+"/"
        refs="".join('<li><a href="'+esc(u)+'">'+esc(urlparse(u).netloc)+'</a></li>' for u in r["sources"] if safe_url(u))
        related=[x for x in records if x["id"]!=r["id"] and (x["section"]==r["section"] or set(x["sources"])&set(r["sources"]))][:6]
        links="".join('<li><a href="/ideas/'+esc(x["id"])+'/">'+esc(x["title"])+'</a></li>' for x in related)
        body='<p><a href="/sections/'+str(r["section"])+'/">'+esc(name)+'</a> · Editorial draft</p><h1>'+esc(r["title"])+'</h1><h2 lang="hi">'+esc(r["hi_title"])+'</h2><article><h2>Understand the idea</h2><p>'+esc(r["description"])+'</p><h2 lang="hi">सरल हिंदी में</h2><p lang="hi">'+esc(r["hi"])+'</p><h2>Example or reflection</h2><p>'+esc(r["example"])+'</p></article><h2>Read further</h2><ul>'+refs+'</ul><h2>Related reading</h2><ul>'+links+'</ul>'
        if r.get("quote"):body='<blockquote>'+esc(r["quote"])+'<p><small>'+esc(r.get("attribution"))+'</small></p></blockquote>'+body
        if r.get("kind")=="paraphrase_not_quote":body+='<p class="notice">Original paraphrase or thematic note, not a verified verbatim quotation.</p>'
        write("ideas/"+r["id"]+"/index.html",page(r["title"],body+save_controls(r["title"])))
        search=" ".join(str(r.get(k,"")) for k in ["title","hi_title","description","hi","example"])+" "+name
        cards.append((r["section"],'<article class="card" data-search="'+esc(search)+'"><small>'+esc(name)+'</small><h3><a href="'+link+'">'+esc(r["title"])+'</a></h3><p lang="hi">'+esc(r["hi_title"])+'</p><p>'+esc(r["description"])+'</p></article>'))
    for n in range(2,len(SECTIONS)+1):
        name=SECTIONS[n-1]
        body='<h1>'+esc(name)+'</h1><p>'+str(counts[n])+' editorial entries · source-linked, review pending.</p><label>Search <input id="query" type="search"></label><p id="results" aria-live="polite"></p><div class="grid">'+''.join(c for i,c in cards if i==n)+'</div>'
        write("sections/"+str(n)+"/index.html",page(name,body))
    write("ideas/index.html",page("Knowledge explorer",'<h1>Explore ideas</h1><label>Search <input id="query" type="search" placeholder="English or Hindi"></label><button id="random">Random idea</button><p id="results"></p><div class="grid">'+''.join(c for _,c in cards)+'</div>'))
    return counts,cards

def build():
    OUT.mkdir(exist_ok=True)
    write("assets/site.css",CSS);write("assets/site.js",JS)
    knowledge_counts,knowledge_cards=knowledge_sections()
    author_cards=authors()
    external_cards=external_poetry()
    base=DATA/"generated"
    index=read(base/"index.json")
    coverage=read(base/"coverage.json")
    dictionary=read(DATA/"dictionary/seed.json")
    lexical_file=DATA/"dictionary/wiktionary-candidates.json"
    lexical=read(lexical_file).get("entries",{}) if lexical_file.exists() else {}
    for word,item in lexical.items():
        d=dictionary.setdefault(word,{"hi":"","en":"","status":"open_dictionary_candidate"})
        d["lexical"]=item
        if not d.get("en"):d["en"]="; ".join(item["english_senses"][:5])
    editorial_file=DATA/"dictionary/editorial-gloss-candidates.json"
    editorial=read(editorial_file).get("entries",{}) if editorial_file.exists() else {}
    for word,items in editorial.items():
        d=dictionary.setdefault(word,{"hi":"","en":"","status":"previous_context_candidate"})
        d["editorial"]=items
        if not d.get("hi"):d["hi"]="; ".join(dict.fromkeys(x["hi"] for x in items))
        if not d.get("en"):d["en"]="; ".join(dict.fromkeys(x["en"] for x in items))
    overlays={}
    for f in sorted((DATA/"annotations").glob("*.json")):
        for a in read(f):
            rid=a.get("record_id") or a.get("id")
            if rid in overlays: raise ValueError("Duplicate annotation overlay: "+rid)
            overlays[rid]=a
    cards=[];types=Counter(); annotated=0;review=0;completed=0;audit=[]
    form_names={"ghazal":"ग़ज़ल","rubai":"रुबाई","other":"अन्य रचना"}
    for card_no,entry in enumerate(index,1):
        r=read(base/entry["file"]);rid=r["id"]
        if rid!=entry["id"] or not re.fullmatch(r"[a-z0-9-]+",rid):raise ValueError("Invalid record ID")
        a=overlays.get(rid,{})
        title=r.get("title_ur") or entry["path"]
        kind=r.get("type","other");types[kind]+=1
        from poetry_source import recover_blocks
        blocks=recover_blocks(r)
        needs_review=not blocks or any(b.get("status")=="needs_markup_review" for b in blocks)
        if needs_review:review+=1
        # Overlay text must match parsed source in sequence before translations are displayed.
        source_lines=[line for b in blocks for stanza in b.get("stanzas",[]) for line in stanza]
        aligned=bool(a) and a.get("urdu")==source_lines
        if aligned:annotated+=1
        from import_ghalib import tokenize
        expected={(bi,si,li,ti):word for bi,b in enumerate(blocks) for si,stanza in enumerate(b.get("stanzas",[])) for li,line in enumerate(stanza) for ti,word in enumerate(tokenize(line))}
        actual={(x["block"],x["stanza"],x["line"],x["token"]):x for x in a.get("tokens",[])} if aligned else {}
        covered=sum(1 for k,w in expected.items() if k in actual and actual[k].get("surface")==w and actual[k].get("meaning_hi"))
        complete=bool(aligned and not needs_review and expected and covered==len(expected)==len(actual)==len(a.get("tokens",[])) and all(len(a.get(field,[]))==len(source_lines) and all(isinstance(v,str) and v.strip() for v in a[field]) for field in ("hi","roman")) and all(a.get(f) for f in ("translation_hi","interpretation_hi")))
        reader=[]; line_no=0; clickable=0
        for bi,b in enumerate(blocks):
            if b.get("status")=="needs_markup_review":
                continue
            for si,stanza in enumerate(b.get("stanzas",[])):
                stanza_html=[]
                for li,line in enumerate(stanza):
                    hindi=(a.get("hi") or []) if aligned else []
                    roman=(a.get("roman") or []) if aligned else []
                    if line_no<len(hindi) and hindi[line_no]:
                        if line_no<len(roman) and roman[line_no]:
                            words=tokenize(line)
                            def gloss(index,word):
                                item=actual.get((bi,si,li,index),{})
                                return item.get("meaning_hi") if item.get("surface")==word else None
                            line_html,n=interactive_line(rid,line_no,words,hindi[line_no],roman[line_no],
                                                         [gloss(i,w) for i,w in enumerate(words)])
                            clickable+=n
                        else:line_html=esc(hindi[line_no])
                        stanza_html.append('<p class="verse-line">'+line_html+'</p>')
                    line_no+=1
                if stanza_html:reader.append('<div class="stanza">'+''.join(stanza_html)+'</div>')
        complete=complete and clickable==covered
        if complete:completed+=1
        audit.append({"id":rid,"title":title,"complete_draft":complete,"markup_review":needs_review,
                      "expected_words":len(expected),"contextual_words":covered,"interactive_words":clickable})
        source=safe_url(r.get("source_url"))
        forms=form_names.get(kind,"अन्य रचना")
        hindi_title=a["hi"][0] if reader and a.get("hi") and a["hi"][0] else forms+" "+str(card_no)
        status="complete" if complete else "review" if needs_review else "annotated" if reader else "pending"
        label={"complete":"अर्थ सहित · संपादन शेष","review":"मूल पाठ की जाँच बाकी",
               "annotated":"कुछ शब्दों के अर्थ बाकी","pending":"हिंदी पाठ तैयार नहीं"}[status]
        interpretation=""
        if aligned:
            for field,label_hi in [("translation_hi","सरल हिंदी अर्थ"),("interpretation_hi","भावार्थ")]:
                if a.get(field):interpretation+='<section><h2>'+label_hi+'</h2><p style="white-space:pre-line">'+esc(a[field])+'</p></section>'
        if reader:
            poem='<p class="reader-intro muted">शब्द पर टैप करें। उसका रोमन उच्चारण और इस पंक्ति में उसका हिंदी अर्थ दिखेगा।</p><article class="poetry-reader">'+''.join(reader)+'</article>'
            if clickable<len(expected):
                poem+='<p class="notice">कुछ शब्दों का अर्थ अभी सीधे पंक्ति में उपलब्ध नहीं है।</p>'
        else:
            poem='<p class="notice">इस रचना का हिंदी पाठ और शब्दार्थ अभी तैयार नहीं हैं। नीचे मूल स्रोत दिया गया है।</p>'
        body='<p><a href="/poetry/">← कविता-संग्रह</a> · मिर्ज़ा ग़ालिब · '+esc(forms)+'</p><h1 class="poetry-heading">'+esc(hindi_title)+'</h1><p class="muted">'+label+'</p>'+poem+interpretation
        body+='<h2>मूल पाठ और स्रोत</h2><p>जावेरिया मसूद / उर्दू महफ़िल। डिजिटल संस्करण: सआदत। '+('<a href="'+esc(source)+'">मूल संस्करण देखें</a>' if source else 'मूल स्रोत का लिंक उपलब्ध नहीं है।')+'</p>'
        if clickable:
            body+=meaning_panel("इस पंक्ति में शब्द का अर्थ · संपादन शेष")
        write("poetry/"+rid+"/index.html",poetry_page(hindi_title,body+save_controls(hindi_title,lang="hi")))
        search=" ".join([title,entry["path"],kind,forms,"Mirza Ghalib ग़ालिब غالب",hindi_title,*source_lines,*((a.get("hi") or []) if aligned else []),*((a.get("roman") or []) if aligned else []),*((a.get("english_lines") or []) if aligned else []),*((a.get("themes") or []) if aligned else [])])
        cards.append('<article class="card" data-search="'+esc(search)+'" data-kind="'+esc(kind)+'" data-status="'+status+'"><a class="poetry-card-title" lang="hi" href="/poetry/'+rid+'/">'+esc(hindi_title)+'</a><br><small lang="hi">'+esc(forms)+' · '+label+'</small></article>')
    write("poetry/coverage.json",json.dumps({"records":len(index),"complete_drafts":completed,"entries":audit},ensure_ascii=False,indent=2))
    options="".join('<option value="'+esc(k)+'">'+esc(form_names.get(k,"अन्य रचना"))+' ('+str(v)+')</option>' for k,v in sorted(types.items()))
    body='<h1>कविता और शायरी</h1><section class="card"><h2>अहमद फ़राज़</h2><p>चुनी हुई ग़ज़लें और नज़्में: हिंदी परिचय, शब्दार्थ और मूल रचना के लिंक।</p><a href="/poetry/ahmad-faraz/">फ़राज़ का संग्रह खोलें →</a></section><h2>मिर्ज़ा ग़ालिब की रचनाएँ</h2><p>मिर्ज़ा ग़ालिब की रचनाएँ देवनागरी में पढ़ें। किसी शब्द पर टैप करके उसका रोमन उच्चारण और सरल हिंदी अर्थ देखें।</p><p class="muted">'+str(completed)+' रचनाएँ शब्दार्थ सहित उपलब्ध हैं। संग्रह में कुल '+str(len(index))+' स्रोत प्रविष्टियाँ हैं, जिनमें अलग-अलग पाठ और अन्य रचना-रूप भी शामिल हैं।</p><div class="row poetry-catalog"><label>खोजें <input id="query" type="search" placeholder="जैसे: दिल, ग़ालिब या ishq"></label><label>रचना का प्रकार <select id="kind"><option value="">सभी प्रकार</option>'+options+'</select></label><label>उपलब्धता <select id="status"><option value="complete" selected>अर्थ सहित</option><option value="">सभी स्रोत प्रविष्टियाँ</option><option value="annotated">कुछ अर्थ बाकी</option><option value="pending">हिंदी पाठ बाकी</option><option value="review">मूल पाठ की जाँच बाकी</option></select></label><button id="random" type="button">कोई रचना खोलें</button></div><p id="results" aria-live="polite"></p><div class="grid">'+''.join(cards)+'</div>'
    write("poetry/index.html",poetry_page("कविता और शायरी",body))
    rows=[]
    for word,d in sorted(dictionary.items()):
        lex=d.get("lexical",{})
        devanagari=" / ".join(lex.get("devanagari",[])[:3])
        roman=" / ".join(lex.get("roman",[])[:3])
        refs=" ".join('<a href="'+esc(u)+'">Wiktionary</a>' for u in lex.get("source_pages",[])[:2] if safe_url(u))
        if d.get("editorial"):
            refs+=" "+" ".join('<a href="/poetry/'+esc(e["record_id"])+'/">Earlier poetic usage</a>' for e in d["editorial"][0]["examples"][:1])
        rows.append('<tr data-search="'+esc(" ".join([word,d.get("hi",""),d.get("en",""),devanagari,roman]))+'"><td lang="ur" dir="rtl">'+esc(word)+'</td><td>'+esc(devanagari)+'</td><td>'+esc(roman)+'</td><td lang="hi">'+esc(d.get("hi") or "—")+'</td><td>'+esc(d.get("en"))+'</td><td>'+refs+'</td></tr>')
    write("dictionary/index.html",page("Literary dictionary",'<h1>Literary dictionary</h1><p>General lexical candidates and previous poetic glosses; not verified meanings in a new context. Devanagari spellings and Roman forms are not Hindi definitions.</p><p>Wiktionary contributors via Kaikki/wiktextract (Tatu Ylonen), selected and normalized for AirArchives; <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. <a href="https://kaikki.org/dictionary/Urdu/">Source data</a>.</p><label>Search <input id="query" type="search" placeholder="Urdu, Hindi, Roman or English"></label><p id="results"></p><div class="table-scroll"><table><thead><tr><th>Urdu</th><th>Devanagari</th><th>Roman</th><th>Hindi meaning</th><th>English meaning</th><th>Source</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'))
    sections='<div class="grid">'+''.join('<div class="card">'+('<a href="/poetry/">'+esc(s)+'</a><p>'+str(len(index))+' source records</p>' if i==0 else '<a href="/sections/'+str(i+1)+'/">'+esc(s)+'</a><p>'+str(knowledge_counts[i+1])+' editorial entries</p>')+'</div>' for i,s in enumerate(SECTIONS))+'</div>'
    stats=[(len(index),"Literary source records"),(len(dictionary),"Dictionary entries (draft)"),(completed,"Fully enriched poetry drafts"),(annotated,"Aligned annotation overlays"),(review,"Records requiring markup review"),(sum(knowledge_counts.values()),"Knowledge entries (draft)")]
    write("index.html",page("An Archive of Human Thought",'<p class="muted">Literature · Wisdom · Ideas</p><h1>An Archive of Human Thought.</h1><p>Explore literature and the ideas that shape the way we understand the world.</p><p><a class="primary" href="/search/">Explore the archive →</a> <a href="/poetry/">Read poetry</a> · <a href="/dictionary/">Open dictionary</a></p><div class="feature"><div><small>FEATURED IDEA</small><h2>What would change your mind?</h2><p>Discover the art of questioning your own assumptions.</p><a href="/ideas/what-would-change/">Explore the question</a></div><div><small>FEATURED POET</small><h2>Mirza Ghalib</h2><p>Explore the language of desire, longing and existence.</p><a href="/authors/mirza-ghalib/">Meet the poet</a></div></div><div class="grid">'+''.join('<div class="card"><div class="stat">'+str(n)+'</div>'+esc(label)+'</div>' for n,label in stats)+'</div><h2>Explore the archive</h2>'+sections))
    write("search/index.html",page("Universal search",'<h1>Search AirArchives</h1><p>Search indexed poetry, poets and intellectual entries in their available languages.</p><label>Search <input id="query" type="search" placeholder="Desire, Ghalib, philosophy, عشق"></label><p id="results" aria-live="polite"></p><div class="grid">'+''.join(author_cards+external_cards+[c for _,c in knowledge_cards]+cards)+'</div>'))
    write("saved/index.html",page("My reading list",'<h1>My reading list</h1><p>Bookmarks and notes are stored locally on this device.</p><div id="saved-list"></div>'))
    write("about/index.html",page("About",'<h1>About AirArchives</h1><p>A data-first archive of human thought. The initial collection uses the CC0 Ghalib web edition. The original edition, variants and draft annotation status are preserved. Contemporary copyrighted texts require permission.</p><p><a href="https://github.com/akggautamasar/AirxArchives">Source repository</a> · <a href="https://github.com/saadatm/ghalib">Ghalib source edition</a></p>'))
    print(json.dumps({"source_records":len(index),"dictionary_entries":len(dictionary),"aligned_overlays":annotated,"markup_review":review,"forms":dict(types)},ensure_ascii=False))
if __name__=="__main__":
    build()
