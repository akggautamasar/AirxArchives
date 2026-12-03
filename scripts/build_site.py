#!/usr/bin/env python3
"""Build the read-only AirArchives website from checked-in source records."""
import html
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse, quote_plus
from hindi_reader import interactive_line, word_button
import discovery
import reader_tools

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/poetry"
OUT = ROOT / "dist"
SECTIONS = ["Poetry & Literature", "Great Quotations", "Psychology", "Philosophy", "Logical Fallacies", "Mental Models", "Cognitive Biases", "Great Thinkers", "Books & Essays", "Thought Experiments", "Life & Wisdom", "Historical Ideas", "Human Behaviour", "Relationships", "Intellectual Concepts", "Paradoxes", "Schools of Thought", "Socratic Questions"]
ASSET_TAG = ""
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
const theme=$('#theme'), themes=['light','sepia','dark'];
function useTheme(t){document.documentElement.dataset.theme=t;theme.value=t;try{localStorage.setItem('air-theme',t)}catch(e){}}
let activeTheme='light';
try{const t=localStorage.getItem('air-theme');if(themes.includes(t))activeTheme=t}catch(e){}
useTheme(activeTheme);theme.addEventListener('change',()=>{if(themes.includes(theme.value))useTheme(theme.value)});
function norm(s){return s.normalize('NFKC').replace(/[\\u064b-\\u065f\\u0670\\u0640]/g,'').toLowerCase().trim()}
const q=$('#query'),kind=$('#kind'),status=$('#status'),items=[...document.querySelectorAll('[data-search]')];
function filter(){let n=0;for(const el of items){let ok=(!q||norm(el.dataset.search).includes(norm(q.value)))&&(!kind||!kind.value||el.dataset.kind===kind.value)&&(!status||!status.value||el.dataset.status===status.value);el.hidden=!ok;if(ok)n++}if($('#results'))$('#results').textContent=n+(document.documentElement.lang==='hi'?' रचनाएँ':' results')}
if(q&&!document.querySelector('[data-discovery]')){q.addEventListener('input',filter);if(kind)kind.addEventListener('change',filter);if(status)status.addEventListener('change',filter);filter()}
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
    asset=lambda name: '/assets/'+name+('?v='+ASSET_TAG if ASSET_TAG else '')
    assets=''.join('<link rel="stylesheet" href="'+asset(name)+'">' for name in ('site.css','discovery.css','reader-tools.css'))
    assets+=''.join('<script src="'+asset(name)+'" defer></script>' for name in ('site.js','discovery.js','reader-tools.js'))
    return ('<!doctype html><html lang="'+lang+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="AirArchives: read poetry, browse original sources, and explore ideas across 18 interconnected shelves."><title>'+esc(title)+' | AirArchives</title>'+assets+'</head><body>'
            '<a href="#main" class="skip-link">Skip to content</a><header><a class="brand" href="/">AirArchives</a><nav aria-label="Main navigation"><a href="/poetry/">Poetry</a><a href="/ideas/">Ideas</a><a href="/dictionary/">Dictionary</a><a href="/search/">Search</a><a href="/learn/">Learn</a><a href="/saved/">Saved</a><label class="sr-only" for="theme">Colour theme</label><select id="theme"><option value="light">Light</option><option value="sepia">Sepia</option><option value="dark">Dark</option></select></nav></header><main id="main">'+body+'</main>'
            '<footer>Made with ❤️ by Air · An Archive of Human Thought <p><a href="/about/">About &amp; sources</a> · <a href="/authors/">Poet directory</a> · <a href="/graph/">Knowledge graph</a></p></footer></body></html>')
def poetry_page(title, body):
    page_html=page(title,body,lang="hi").replace(' · An Archive of Human Thought',' · मानव विचारों का संग्रह')
    nav={"Poetry":"कविता","Dictionary":"शब्दकोश","Ideas":"विचार","Poets":"शायर",
         "Search":"खोज","Saved":"सहेजी गई रचनाएँ","Learn":"अभ्यास","Light":"उजला","Dark":"गहरा","Sepia":"सेपिया",
         "Colour theme":"रंग","Skip to content":"मुख्य सामग्री","About &amp; sources":"परिचय और स्रोत","Poet directory":"शायरों की सूची","Knowledge graph":"ज्ञान-मानचित्र"}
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
            '<p id="meaning-hi"></p><small>'+esc(note)+'</small></div>'+reader_tools.word_save_control()+'</aside>')

def external_poetry(graph):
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
        write(path.strip("/")+"/index.html",poetry_page(title,body+graph.links(path,hindi=True)+meaning_panel("चुने हुए शब्द का हिंदी अर्थ")+save_controls(title,lang="hi")))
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
    write("poetry/ahmad-faraz/index.html",poetry_page(poet,body+graph.links(base,hindi=True)+save_controls(poet,lang="hi")))
    return cards

def authors(people,graph):
    cards=[]
    for p in people:
        aid=p["id"]
        if not re.fullmatch(r"[a-z0-9-]+",aid):raise ValueError("Invalid author ID")
        path="/authors/"+aid+"/"
        local='<p><a href="/poetry/">Explore the local Ghalib collection</a></p>' if p["mode"]=="local_corpus" else '<p class="notice">Catalogue profile; full works are linked where available, not republished here.</p>'
        if aid=="ahmad-faraz":
            local='<p><a class="primary" lang="hi" href="/poetry/ahmad-faraz/">ग़ज़लें और नज़्में पढ़ें →</a></p>'
        meta=' · '.join(x for x in [p.get("years"),p.get("era"),", ".join(p.get("languages",[]))] if x)
        source='<p><a href="'+esc(safe_url(p["source"]))+'">Read the source profile or catalogue ↗</a></p>'
        for src in p.get("catalogue_links",[]):
            if safe_url(src.get("url")):source+='<p><a href="'+esc(src["url"])+'">'+esc(src["label"])+'</a></p>'
        body=('<p><a href="/authors/">← Poet directory</a></p><h1>'+esc(p["name"])+'</h1><h2 lang="hi">'+esc(p["hi"])+'</h2>'+
              ('<p class="urdu" lang="ur" dir="rtl">'+esc(p["ur"])+'</p>' if p.get("ur") else '')+
              '<p class="author-meta">'+esc(meta)+'</p><article><p>'+esc(p["about"])+'</p>'+
              ('<p lang="hi">'+esc(p["about_hi"])+'</p>' if p.get("about_hi") else '')+'</article>'+local+
              ('<p class="muted">'+esc(p["rights_note"])+'</p>' if p.get("rights_note") else '')+
              ('<p class="muted" lang="hi">'+esc(p["rights_note_hi"])+'</p>' if p.get("rights_note_hi") else '')+source+graph.links(path))
        write(path.strip("/")+"/index.html",page(p["name"],body+save_controls(p["name"])))
        search=" ".join([p["name"],p["hi"],p.get("ur") or "",p["about"],p.get("era") or "",*p.get("languages",[]),*p.get("aliases",[])])
        cards.append('<article class="card" data-search="'+esc(search)+'" data-kind="'+esc(p.get("era",""))+'"><h3><a href="'+path+'">'+esc(p["name"])+'</a></h3><p lang="hi">'+esc(p["hi"])+'</p><small>'+esc(meta)+'</small></article>')
    eras=sorted({p["era"] for p in people if p.get("era")})
    options="".join('<option>'+esc(e)+'</option>' for e in eras)
    write("authors/index.html",page("Poet directory",'<h1>Poet directory</h1><p>'+str(len(people))+' source-linked profiles across literary traditions.</p><div class="row"><label>Search <input id="query" type="search" placeholder="Poet or language"></label><label>Period <select id="kind"><option value="">All periods</option>'+options+'</select></label></div><p id="results" aria-live="polite"></p><div class="grid">'+''.join(cards)+'</div>'))

def knowledge_sections(records, graph):
    counts=Counter();cards=[]
    for r in records:
        counts[r["section"]]+=1
        name=SECTIONS[r["section"]-1]
        link="/ideas/"+r["id"]+"/"
        refs="".join('<li><a href="'+esc(u)+'">'+esc(urlparse(u).netloc+urlparse(u).path)+'</a></li>' for u in r["sources"] if safe_url(u))
        tags='<div class="chip-list">'+''.join('<a href="/search/?q='+esc(quote_plus(tag))+'">'+esc(tag)+'</a>' for tag in r.get("tags",[]))+'</div>'
        deep=""
        for key,heading in (("detail","How it works"),("limits","What it does not show")):
            if r.get(key):deep+='<section><h2>'+heading+'</h2><p>'+esc(r[key])+'</p></section>'
        pref='<p class="notice">A paraphrase, not a verbatim quotation.</p>' if r.get("kind")=="paraphrase_not_quote" else ''
        quote=''
        if r.get("quote"):
            quote='<blockquote>'+esc(r["quote"])+'<p><small>'+esc(r.get("attribution"))+'</small></p></blockquote>'
            if r.get("quote_context"):quote+='<p class="muted">'+esc(r["quote_context"])+'</p>'
        body=('<p><a href="/sections/'+str(r["section"])+'/">'+esc(name)+'</a> · Source-linked editorial entry</p><h1>'+esc(r["title"])+'</h1><p lang="hi">'+esc(r["hi_title"])+'</p>'+
              tags+pref+quote+'<article class="article-steps"><section><h2>At a glance</h2><p class="article-intro">'+esc(r["description"])+'</p><h3 lang="hi">सरल हिंदी में</h3><p lang="hi">'+esc(r["hi"])+'</p></section>'+deep+
              '<section><h2>Example or reflection</h2><p>'+esc(r["example"])+'</p></section></article>'+
              graph.links(link)+'<h2>Sources and further reading</h2><ul class="source-list">'+refs+'</ul>')
        write(link.strip("/")+"/index.html",page(r["title"],body+save_controls(r["title"])))
        search=" ".join(str(r.get(k,"")) for k in ["title","hi_title","description","hi","example","tags"])+" "+name
        cards.append((r["section"],'<article class="card" data-search="'+esc(search)+'"><small>'+esc(name)+'</small><h3><a href="'+link+'">'+esc(r["title"])+'</a></h3><p lang="hi">'+esc(r["hi_title"])+'</p><p>'+esc(r["description"])+'</p></article>'))
    shelves="".join('<a class="shelf" href="/sections/'+str(n)+'/"><span class="shelf-icon" aria-hidden="true">'+discovery.ICONS[n-1]+'</span><span><strong>'+esc(SECTIONS[n-1])+'</strong><small>'+str(counts[n])+' entries</small></span></a>' for n in range(2,len(SECTIONS)+1))
    for n in range(2,len(SECTIONS)+1):
        name=SECTIONS[n-1]
        body='<p><a href="/ideas/">← All knowledge shelves</a></p><h1>'+esc(name)+'</h1><p>'+str(counts[n])+' source-linked entries. Editorial text is distinguished from the cited source.</p><div class="row"><label>Search this shelf <input id="query" type="search"></label><button id="random" type="button">Random entry</button></div><p id="results" aria-live="polite"></p><div class="grid">'+''.join(c for i,c in cards if i==n)+'</div>'
        write("sections/"+str(n)+"/index.html",page(name,body))
    write("ideas/index.html",page("Knowledge explorer",'<p class="eyebrow">Ideas and inquiry</p><h1>Explore the knowledge shelves</h1><div class="chip-list"><a href="/graph/">Knowledge graph</a><a href="/timeline/">Intellectual timeline</a><a href="/learn/">Guided practice</a></div><div class="shelves">'+shelves+'</div><section><h2>All entries</h2><div class="row"><label>Filter <input id="query" type="search" placeholder="English or Hindi"></label><button id="random" type="button">Random idea</button></div><p id="results" aria-live="polite"></p><div class="grid">'+''.join(c for _,c in cards)+'</div></section>'))
    return counts

def index_release(records, claimed, collection, poem_index, overlays):
    graph=discovery.Graph();public={}
    def add(d):
        graph.node(d)
        public[d["path"]]=d
    for n, name in enumerate(SECTIONS,1):
        if n==1:add(discovery.doc("/poetry/",name,n,"Shelf",langs=("Hindi","Urdu")))
        else:add(discovery.doc("/sections/"+str(n)+"/",name,n,"Shelf",langs=("Hindi","English")))
    for p in claimed:
        langs=tuple(dict.fromkeys(["English","Hindi",*(p.get("languages") or (["Urdu"] if p.get("ur") else []))]))
        add(discovery.doc("/authors/"+p["id"]+"/",p["name"],1,"Poet profile",
            summary=p["about"],text=" ".join([p.get("about_hi") or "",p.get("years") or "",p.get("era") or ""]),
            aliases=(p["hi"],p.get("ur") or "",*p.get("aliases",[])),langs=langs))
    faraz_path="/poetry/ahmad-faraz/"
    add(discovery.doc(faraz_path,collection["poet"],1,"Poetry collection",summary=collection["bio_hi"],
                      aliases=("Ahmad Faraz","Ahmed Faraz","احمد فراز","शायरी","घज़ल","ग़ज़ल"),langs=("Urdu","Hindi","Roman Urdu"),availability="source"))
    for r in collection["works"]:
        d=discovery.doc(faraz_path+r["id"]+"/",r["title"],1,"Ghazal reading guide" if r["kind"]=="ghazal" else "Nazm reading guide",
            summary=r["note_hi"],text=" ".join(v for row in r["words"] for v in row),langs=("Urdu","Hindi","Roman Urdu"),
            aliases=(r["roman"],collection["poet"],"Ahmad Faraz","احمد فراز","ग़ज़ल","शायरी"),availability="source")
        add(d)
    for row in poem_index:
        rid=row["id"]; a=overlays.get(rid,{})
        t=(a.get("hi") or ["ग़ालिब · "+str(row["_number"])])[0]
        ro=(a.get("roman") or [""])[0]
        add(discovery.doc("/poetry/"+rid+"/",t,1,"Ghalib poem",
            summary=a.get("translation_hi") or "Source edition indexed; Hindi reading is pending.",
            langs=("Urdu","Hindi","Roman Urdu") if a else ("Urdu",),aliases=(ro,"Mirza Ghalib","मिर्ज़ा ग़ालिब", "غالب"),
            availability="readable" if a else "pending",text=" ".join([row["path"],row["type"],*a.get("themes",[])])))
    valid_ids=set()
    for r in records:
        i=r["id"]
        if i in valid_ids or not re.fullmatch(r"[a-z0-9-]+",i) or not 2<=r["section"]<=len(SECTIONS):
            raise ValueError("Invalid or duplicate knowledge entry: "+i)
        if not r.get("sources") or not all(safe_url(src) for src in r["sources"]):raise ValueError("Missing source: "+i)
        valid_ids.add(i)
        add(discovery.doc("/ideas/"+i+"/",r["title"],r["section"],SECTIONS[r["section"]-1],
              summary=r["description"],text=" ".join([r["hi"],r["example"],r.get("detail") or "",*r.get("tags",[])]),
              langs=("English","Hindi"),aliases=(r["hi_title"],*r.get("aliases",[]))))
    path_for=lambda i:"/ideas/"+i+"/"
    for r in records:
        src=path_for(r["id"])
        graph.link(src,"/sections/"+str(r["section"])+"/","belongs to")
        for rel in r.get("related",[]):
            dst=path_for(rel["id"])
            if dst not in public:raise ValueError("Unknown related entry: "+dst)
            graph.link(src,dst,rel["type"])
    for src,dst,rel in discovery.CURATED:
        graph.link(path_for(src),path_for(dst),rel)
    for path in list(public):
        if path.startswith(faraz_path) and path!=faraz_path:graph.link(path,faraz_path,"part of")
        elif path.startswith("/poetry/ghalib-") and public[path]["availability"]=="readable":
            graph.link(path,"/authors/mirza-ghalib/","authored by")
    graph.link(faraz_path,"/authors/ahmad-faraz/","authored by")
    ghalib_poem="/poetry/ghalib-8b037f2243e27acd/"
    for slug,rel in (("hedonic-adaptation","illustrates"),("desire","examines"),("stoicism","contrasts with"),("what-would-change","relates to")):
        graph.link(ghalib_poem,path_for(slug),rel)
    graph.link(faraz_path+"ab-ke-ham-bichhde/",path_for("reconstructive-memory"),"relates to")
    graph.link(faraz_path+"dost-ban-kar/",path_for("attachment"),"relates to")
    graph.link(faraz_path+"mat-qatl-karo/",path_for("conformity"),"contrasts with")
    return public,graph

def build():
    global ASSET_TAG
    OUT.mkdir(exist_ok=True)
    filenames={"site.css":CSS,"site.js":JS,"reader-tools.css":reader_tools.CSS,"reader-tools.js":reader_tools.JS}
    for k in ("discovery.css","discovery.js"):
        filenames[k]=(ROOT/"assets"/k).read_text(encoding="utf-8")
    for k,v in filenames.items():write("assets/"+k,v)
    ASSET_TAG=hashlib.sha256("".join(filenames.values()).encode()).hexdigest()[:10]
    records=[r for f in sorted((ROOT/"data/knowledge").glob("*entries.json")) for r in read(f)]
    people=read(DATA/"author-directory.json")
    collection=read(DATA/"collections/ahmad-faraz.json")
    reading_notes=read(DATA/"editorial/reading-notes.json")
    base=DATA/"generated"
    index=read(base/"index.json")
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
    for n,row in enumerate(index,1):row["_number"]=n
    docs,graph=index_release(records,people,collection,index,overlays)
    external_poetry(graph)
    knowledge_counts=knowledge_sections(records,graph)
    authors(people,graph)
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
        pid="/poetry/"+rid+"/"
        d=docs[pid]
        d.update(title=hindi_title,availability="readable" if complete else "source" if reader else "pending")
        graph.nodes[pid]["title"]=hindi_title
        label={"complete":"अर्थ सहित · संपादन शेष","review":"मूल पाठ की जाँच बाकी",
               "annotated":"कुछ शब्दों के अर्थ बाकी","pending":"हिंदी पाठ तैयार नहीं"}[status]
        interpretation=""
        if aligned:
            for field,label_hi in [("translation_hi","सरल हिंदी अर्थ"),("interpretation_hi","भावार्थ")]:
                if a.get(field):interpretation+='<section><h2>'+label_hi+'</h2><p style="white-space:pre-line">'+esc(a[field])+'</p></section>'
        if rid in reading_notes and complete:
            commentary=reading_notes[rid]
            stanza_count=sum(len(b.get("stanzas",[])) for b in blocks)
            if stanza_count!=len(commentary["notes_hi"]):raise ValueError("Stanza notes do not match "+rid)
            stanzas=''.join('<details class="card"><summary>शेर '+str(i)+'</summary><p>'+esc(note)+'</p></details>'
                             for i,note in enumerate(commentary["notes_hi"],1))
            interpretation+=('<section><h2>बनावट और तुक</h2><dl><dt>रचना का रूप</dt><dd>'+esc(commentary["form_hi"])+'</dd>'
                             '<dt>रदीफ़ · दोहराया गया शब्द</dt><dd>'+esc(commentary["radeef_hi"])+'</dd>'
                             '<dt>क़ाफ़िया · रदीफ़ से पहले की तुक</dt><dd>'+esc(commentary["qafia_hi"])+'</dd></dl></section>'
                             '<section><h2>शेर-दर-शेर पढ़ें</h2><p class="muted">AirArchives की मूल व्याख्या; अन्य पाठ भी संभव हैं।</p>'+stanzas+'</section>')
        if reader:
            poem='<p class="reader-intro muted">शब्द पर टैप करें। उसका रोमन उच्चारण और इस पंक्ति में उसका हिंदी अर्थ दिखेगा।</p><article class="poetry-reader">'+''.join(reader)+'</article>'
            if clickable<len(expected):
                poem+='<p class="notice">कुछ शब्दों का अर्थ अभी सीधे पंक्ति में उपलब्ध नहीं है।</p>'
        else:
            poem='<p class="notice">इस रचना का हिंदी पाठ और शब्दार्थ अभी तैयार नहीं हैं। नीचे मूल स्रोत दिया गया है।</p>'
        body='<p><a href="/poetry/">← कविता-संग्रह</a> · मिर्ज़ा ग़ालिब · '+esc(forms)+'</p><h1 class="poetry-heading">'+esc(hindi_title)+'</h1><p class="muted">'+label+'</p>'+poem+interpretation
        body+='<h2>मूल पाठ और स्रोत</h2><p>जावेरिया मसूद / उर्दू महफ़िल। डिजिटल संस्करण: सआदत। '+('<a href="'+esc(source)+'">मूल संस्करण देखें</a>' if source else 'मूल स्रोत का लिंक उपलब्ध नहीं है।')+'</p>'
        body+=graph.links(pid,hindi=True)
        if clickable:
            body+=meaning_panel("इस पंक्ति में शब्द का अर्थ · संपादन शेष")
        write("poetry/"+rid+"/index.html",poetry_page(hindi_title,body+save_controls(hindi_title,lang="hi")))
        search=" ".join([title,entry["path"],kind,forms,"Mirza Ghalib ग़ालिब غالب",hindi_title,*source_lines,*((a.get("hi") or []) if aligned else []),*((a.get("roman") or []) if aligned else []),*((a.get("english_lines") or []) if aligned else []),*((a.get("themes") or []) if aligned else [])])
        d["text"]+=" "+" ".join([*source_lines[:2],(a.get("roman") or [""])[0]])
        cards.append('<article class="card" data-search="'+esc(search)+'" data-kind="'+esc(kind)+'" data-status="'+status+'"><a class="poetry-card-title" lang="hi" href="/poetry/'+rid+'/">'+esc(hindi_title)+'</a><br><small lang="hi">'+esc(forms)+' · '+label+'</small></article>')
    write("poetry/coverage.json",json.dumps({"records":len(index),"complete_drafts":completed,"entries":audit},ensure_ascii=False,indent=2))
    options="".join('<option value="'+esc(k)+'">'+esc(form_names.get(k,"अन्य रचना"))+' ('+str(v)+')</option>' for k,v in sorted(types.items()))
    body='<h1>कविता और शायरी</h1><p><a href="/authors/">शायरों की सूची: अलग-अलग भाषाओं और दौर की रचनाएँ</a></p><section class="card"><h2>अहमद फ़राज़</h2><p>चुनी हुई ग़ज़लें और नज़्में: हिंदी परिचय, शब्दार्थ और मूल रचना के लिंक।</p><a href="/poetry/ahmad-faraz/">फ़राज़ का संग्रह खोलें →</a></section><h2>मिर्ज़ा ग़ालिब की रचनाएँ</h2><p>मिर्ज़ा ग़ालिब की रचनाएँ देवनागरी में पढ़ें। किसी शब्द पर टैप करके उसका रोमन उच्चारण और सरल हिंदी अर्थ देखें।</p><p class="muted">'+str(completed)+' रचनाएँ शब्दार्थ सहित उपलब्ध हैं। संग्रह में कुल '+str(len(index))+' स्रोत प्रविष्टियाँ हैं, जिनमें अलग-अलग पाठ और अन्य रचना-रूप भी शामिल हैं।</p><div class="row poetry-catalog"><label>खोजें <input id="query" type="search" placeholder="जैसे: दिल, ग़ालिब या ishq"></label><label>रचना का प्रकार <select id="kind"><option value="">सभी प्रकार</option>'+options+'</select></label><label>उपलब्धता <select id="status"><option value="complete" selected>अर्थ सहित</option><option value="">सभी स्रोत प्रविष्टियाँ</option><option value="annotated">कुछ अर्थ बाकी</option><option value="pending">हिंदी पाठ बाकी</option><option value="review">मूल पाठ की जाँच बाकी</option></select></label><button id="random" type="button">कोई रचना खोलें</button></div><p id="results" aria-live="polite"></p><div class="grid">'+''.join(cards)+'</div>'
    from ingested_archive import render as render_ingested
    ingested_count=render_ingested(ROOT,write,poetry_page)
    from private_collection import render as render_private
    render_private(write,poetry_page)
    from collection_snapshot import render as render_collection_snapshot
    collection_snapshot=render_collection_snapshot(ROOT,write,poetry_page)
    body=body.replace("<h1>कविता और शायरी</h1>",'<h1>कविता और शायरी</h1><section class="card"><h2>विस्तारित संग्रह</h2><p>'+format(collection_snapshot["collected_records"],",")+' संग्रहित प्रविष्टियाँ · '+str(collection_snapshot["poets"])+' शायर</p><p><a href="/poetry/sources/">625 ग़ज़लों के स्रोत और संग्रह-सूची →</a></p><p><a href="/poetry/archive/">समीक्षित पूर्ण रचनाएँ · '+str(ingested_count)+'</a></p><p><a href="/poetry/private/">निजी कविता संग्रह खोलें (ZIP)</a></p></section>',1)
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
    stats=[(len(index),"Ghalib source records"),(completed,"Poems with interactive meanings"),
           (sum(x["interactive_words"] for x in audit),"Contextual word occurrences"),
           (len(collection["works"]),"Faraz reading guides"),(len(people),"Poet profiles"),
           (sum(knowledge_counts.values()),"Knowledge entries")]
    sections=[("/poetry/",SECTIONS[0],len(index)+len(collection["works"]),"source records and guides")]
    sections+=[("/sections/"+str(n)+"/", SECTIONS[n-1],knowledge_counts[n],"entries") for n in range(2,len(SECTIONS)+1)]
    featured=[("Poetry of the day",docs["/poetry/ghalib-8b037f2243e27acd/"])]
    spotlights={"Poetry of the day":[docs["/poetry/"+row["id"]+"/"] for row in audit if row["complete_draft"]]}
    from datetime import datetime, timezone
    today=datetime.now(timezone.utc).date().toordinal()
    for label,n in (("Quotation",2),("Psychology",3),("Logical fallacy",5),("Mental model",6),("Featured thinker",8),("Featured book",9),("Socratic question",18)):
        year=[r for r in records if r["section"]==n and (n!=2 or r.get("kind")=="verified_quote")]
        if not year:year=[r for r in records if r["section"]==n]
        if year:
            features=[docs["/ideas/"+r["id"]+"/"] for r in year]
            featured.append((label,features[today%len(features)]))
            spotlights[label]=features
    featured.append(("Poet collection",docs["/poetry/ahmad-faraz/"]))
    recent=list(reversed([docs["/ideas/"+r["id"]+"/"] for r in records if r.get("detail")]))[:6]
    if not recent:recent=[docs["/ideas/"+r["id"]+"/"] for r in records[-6:]]
    write("index.html",page("An Archive of Human Thought",discovery.home(sections,stats,featured,recent,reader_tools.home_fragment())))
    write("search/index.html",page("Universal search",discovery.search_view(SECTIONS)))
    write("graph/index.html",page("Knowledge graph",discovery.graph_view(graph)))
    write("timeline/index.html",page("Intellectual timeline",discovery.timeline(docs,records)))
    write("learn/index.html",page("Learning room",reader_tools.learning_fragment()))
    write("saved/index.html",page("My reading list",'<h1>My reading list</h1><p>Bookmarks and notes are stored locally on this device.</p><div id="saved-list"></div>'+reader_tools.saved_fragment()))
    write("discovery/spotlight.json",json.dumps({k:[{f:d[f] for f in ("path","title","summary")} for d in items]
                                                   for k,items in spotlights.items()},ensure_ascii=False,separators=(",",":")))
    write("discovery/search.json",json.dumps({"entries":list(docs.values())},ensure_ascii=False,separators=(",",":")))
    write("discovery/graph.json",json.dumps(graph.export(),ensure_ascii=False,separators=(",",":")))
    write("discovery/catalogue.jsonl",discovery.jsonl(docs.values()))
    meta={"build_date":discovery.RELEASE_DATE,"sections":len(SECTIONS),"source_records":len(index),"complete_poetry_drafts":completed,
          "pending_poetry_records":len(index)-completed,"source_markup_review":review,"interactive_word_occurrences":sum(x["interactive_words"] for x in audit),
          "ingested_reviewed_records":ingested_count,"faraz_guides":len(collection["works"]),"poet_profiles":len(people),"dictionary_candidates":len(dictionary),
          "knowledge_entries":len(records),"graph_nodes":len(graph.export()["nodes"]),"typed_edges":len(graph.edges),"by_section":dict(knowledge_counts),
          "reviews":{"poetry":"editorial drafts; structural coverage is not scholarly review","dictionary":"contextual suggestions and general lexical candidates shown separately","personal_data":"browser-only"}}
    meta["ingestion_collection"]=collection_snapshot
    write("discovery/manifest.json",json.dumps(meta,ensure_ascii=False,indent=2))
    overview=('<h1>About AirArchives</h1><p>An independent archive of literature and ideas. “Source record” is not the same as a distinct poem or a completed reading. The original CC0 Ghalib edition includes textual variants; later poetry is linked where republication rights have not been established.</p><h2>Editorial and rights policy</h2><p>Hindi meanings are contextual editorial drafts. The standalone dictionary also contains general lexical candidates. Neither is a verified scholarly edition. Book and quotation pages distinguish cited material from the archive’s own interpretations.</p><h2>Privacy</h2><p>Bookmarks, notes, vocabulary and reading progress are stored in your browser, not in a shared account. Export them before clearing browser data.</p><h2>Data and corrections</h2><p><a href="/discovery/manifest.json">Build manifest and actual counts</a> · <a href="/discovery/catalogue.jsonl">Download catalogue metadata (JSONL)</a> · <a href="https://github.com/akggautamasar/AirxArchives">Source repository</a> · <a href="https://github.com/saadatm/ghalib">Ghalib source edition</a></p>')
    write("about/index.html",page("About",overview))
    print(json.dumps({"source_records":len(index),"dictionary_entries":len(dictionary),"aligned_overlays":annotated,"markup_review":review,"forms":dict(types)},ensure_ascii=False))
if __name__=="__main__":
    build()
