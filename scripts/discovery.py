"""Portable discovery features for the static AirArchives release."""
from collections import defaultdict
from html import escape
import json

ICONS = ("❦","❝","◎","◇","⚖","↗","◔","◉","▤","◬","☼","⌛","⇄","♥","✧","∞","⬡","?")
RELEASE_DATE = "2026-12-03"

def esc(value):
    return escape(str(value or ""),quote=True)

def snippet(value, n=165):
    text=" ".join(str(value or "").split())
    return text if len(text)<=n else text[:n].rsplit(" ",1)[0]+"…"

def doc(path, title, section, kind, *, summary="", text="", langs=(), availability="entry", aliases=()):
    return dict(path=path,title=title,section=section,kind=kind,summary=snippet(summary),
                text=text,langs=list(langs),availability=availability,aliases=list(aliases))

class Graph:
    def __init__(self):
        self.nodes={}
        self.edges=set()
        self.neighbors=defaultdict(list)
    def node(self, d):
        path=d["path"]
        if path in self.nodes: raise ValueError("Duplicate discovery path: "+path)
        self.nodes[path]={k:d[k] for k in ("path","title","section","kind")}
    def link(self, source, target, relation):
        if source==target or source not in self.nodes or target not in self.nodes or not relation.strip():return
        e=(source,target,relation)
        if e in self.edges:return
        self.edges.add(e)
        self.neighbors[source].append((target,relation,False))
        self.neighbors[target].append((source,relation,True))
    def export(self):
        return {"nodes":[self.nodes[p] for p in self.nodes if self.neighbors.get(p)],"edges":[{"from":s,"to":t,"label":r} for s,t,r in sorted(self.edges)]}
    def links(self, path, limit=6, hindi=False):
        # Prefer actual editorial links over the generic parent section links.
        others=[(p,r,inc) for p,r,inc in self.neighbors[path] if not p.startswith("/sections/")]
        if not others: return ""
        title="जुड़ी हुई रचनाएँ और विचार" if hindi else "Connected reading"
        labels={"authored by":"के रचनाकार","relates to":"संबंधित विचार","illustrates":"उदाहरण","examines":"विषय","interprets":"व्याख्या","compares with":"तुलना","part of":"संग्रह","contrasts with":"से तुलना"}
        return ('<section class="related"><h2>'+title+'</h2><ul>'+''.join(
            '<li><span class="eyebrow">'+esc(labels.get(r,"संबंधित") if hindi else r)+('</span> <a href="')+esc(p)+'">'+esc(self.nodes[p]["title"])+'</a></li>'
            for p,r,_ in others[:limit])+'</ul><a href="/graph/?node='+esc(path)+'">'+
            ("ज्ञान-मानचित्र खोलें" if hindi else "Open the knowledge graph")+'</a></section>')

# Curated links across sections, independent of inferred categories.
CURATED = (
 ("examined-life","socrates","attributed to"),
 ("examined-life","apology","appears in"),
 ("examined-life","what-would-change","inspires"),
 ("cognitive-dissonance","confirmation-bias","relates to"),
 ("reconstructive-memory","personal-identity","complicates"),
 ("personal-identity","john-locke","developed by"),
 ("personal-identity","prince-cobbler","illustrated by"),
 ("personal-identity","duplication-paradox","challenged by"),
 ("stoicism","meditations","illustrated by"),
 ("stoicism","enchiridion","illustrated by"),
 ("stoic-school","ancient-stoa","developed from"),
 ("stoicism","judgment-pause","applied in"),
 ("marcus-judgment","marcus-aurelius","attributed to"),
 ("meditations","marcus-aurelius","authored by"),
 ("apology","socrates","discusses"),
 ("epictetus-power","enchiridion","appears in"),
 ("hindsight-bias","heuristics","relates to"),
 ("heuristics","anchoring","illustrated by"),
 ("alternative-hypotheses","confirmation-bias","mitigates"),
 ("conformity","social-role","contrasts with"),
 ("conformity","obedience","contrasts with"),
 ("attachment","triangular-love","contrasts with"),
 ("memory-transfer","consciousness-continuity","examines"),
 ("consciousness-continuity","duplication-paradox","challenged by"),
 ("existentialism","existentialist-tradition","belongs to"),
 ("what-is-fair","veil-of-ignorance","examines"),
 ("what-would-change","alternative-hypotheses","applies"),
 ("ignorance-knowledge","socrates","discusses"),
 ("hedonic-adaptation","desire","relates to"),
 ("opportunity-cost","inversion","compares with"),
 ("anchoring","framing-effect","contrasts with"),
 ("confirmation-bias","availability-heuristic","contrasts with"),
)

def home(sections, stats, featured, recent, learning_html):
    section_cards="".join(
        f'<a class="shelf" href="{esc(path)}"><span class="shelf-icon" aria-hidden="true">{ICONS[i]}</span>'
        f'<span><strong>{esc(label)}</strong><small>{esc(count)} {esc(unit)}</small></span></a>'
        for i,(path,label,count,unit) in enumerate(sections))
    featured_html="".join(
        '<article class="dispatch" data-spotlight="'+esc(label)+'"><small class="eyebrow">'+esc(label)+'</small><h3><a href="'+esc(d["path"])+'">'+esc(d["title"])+'</a></h3>'+
        ('<p>'+esc(d["summary"])+'</p>' if d.get("summary") else '')+'</article>'
        for label,d in featured)
    recent_html="".join('<li><a href="'+esc(d["path"])+'">'+esc(d["title"])+'</a> <small>'+esc(d["kind"])+'</small></li>' for d in recent)
    counts="".join(f'<li><strong>{n:,}</strong><span>{esc(label)}</span></li>' for n,label in stats)
    return '''<section class="archive-hero"><div><p class="eyebrow">The independent digital library</p>
    <h1>An Archive of<br>Human Thought.</h1><p>Read poetry in Hindi. Follow an idea across disciplines. Find the original source and make a note of what changes your mind.</p>
    <form class="archive-search" role="search" action="/search/"><label class="sr-only" for="home-search">Search the archive</label><input id="home-search" name="q" type="search" placeholder="Try: फ़राज़, memory, or desire"><button class="primary">Search</button></form>
    <p class="hero-links"><a href="/poetry/">Read poetry</a><a href="/graph/">Explore connections</a><a href="/learn/">Start learning</a></p></div>
    <div class="archive-plate" aria-hidden="true"><svg viewBox="0 0 260 260"><circle cx="130" cy="130" r="94"/><circle cx="130" cy="130" r="69"/><circle cx="130" cy="130" r="40"/><path d="M130 22v216M22 130h216M53 53l154 154M53 207 207 53M130 36l94 94-94 94-94-94z"/><circle class="plate-point" cx="130" cy="130" r="11"/><circle class="plate-point" cx="130" cy="36" r="6"/><circle class="plate-point" cx="224" cy="130" r="6"/><circle class="plate-point" cx="81" cy="179" r="6"/></svg><span>VOL. I · THE OPEN ARCHIVE</span></div></section>'''+(
      '<ul class="archive-counts">'+counts+'</ul>'
      '<section><div class="section-heading"><div><p class="eyebrow">Find a starting point</p><h2>The reading room</h2></div><a class="quiet-button" href="/search/?random=1">Surprise me</a></div><div class="dispatch-grid">'+featured_html+'</div></section>'
      '<section><div class="section-heading"><div><p class="eyebrow">Browse the collection</p><h2>18 shelves, one archive</h2></div><a href="/timeline/">Explore the timeline</a></div><div class="shelves">'+section_cards+'</div></section>'
      '<section class="archive-browse"><div><h2>Recently added</h2><ul>'+recent_html+'</ul></div><div><h2>Browse a theme</h2><div class="chip-list"><a href="/search/?q=desire">Desire</a><a href="/search/?q=identity">Identity</a><a href="/search/?q=memory">Memory</a><a href="/search/?q=justice">Justice</a><a href="/search/?q=separation">Separation</a></div><h3>Browse by language</h3><div class="chip-list"><a href="/search/?lang=Hindi">Hindi</a><a href="/search/?lang=Urdu">Urdu</a><a href="/search/?lang=English">English</a><a href="/search/?lang=Persian">Persian</a><a href="/authors/">By poet and period</a></div></div></section>'+learning_html)

def search_view(sections):
    opt=''.join(f'<option value="{i+1}">{esc(s)}</option>' for i,s in enumerate(sections))
    return '''<p class="eyebrow">Discovery</p><h1>Search AirArchives</h1><p>Find poems, authors and ideas in English, Hindi, Roman Urdu or Urdu script.</p>
    <section class="search-controls" data-discovery aria-label="Search and filter">
    <form id="discovery-form" role="search"><label for="query" class="sr-only">Search the archive</label><div class="archive-search">
    <input id="query" type="search" autocomplete="off" maxlength="140" placeholder="Try फ़राज़ की शायरी or confirmation bias"><button class="primary">Search</button></div></form>
    <div class="search-facets"><label>Shelf <select id="discovery-section"><option value="">All shelves</option>'''+opt+'''</select></label>
    <label>Language <select id="discovery-lang"><option value="">Any language</option><option>Hindi</option><option>Urdu</option><option>English</option><option>Persian</option><option>Sanskrit</option><option>Roman Urdu</option></select></label>
    <label>Availability <select id="discovery-availability"><option value="">Any</option><option value="readable">Poem with word meanings</option><option value="source">Source-linked reading</option><option value="entry">Article or profile</option></select></label></div>
    <div id="discovery-history" class="chip-list" aria-label="Recent searches"></div></section>
    <p id="results" aria-live="polite">Loading the search index…</p><div id="discovery-results" class="grid"></div>
    <button id="discovery-more" type="button" hidden>Show more results</button>
    <noscript><p>JavaScript is needed for live search. <a href="/ideas/">Browse the knowledge sections</a> or <a href="/poetry/">browse poetry</a>.</p></noscript>'''

def graph_view(graph):
    options=''.join(f'<option value="{esc(d["path"])}">{esc(d["title"])}</option>' for d in graph.nodes.values()
                    if graph.neighbors.get(d["path"]) and not d["path"].startswith("/sections/") and not d["path"].endswith("/poetry/"))
    return '''<p class="eyebrow">Discovery</p><h1>Knowledge graph</h1><p>Start from a work or idea, then follow its connections. The labels describe how one entry links to another; they are not claims of equivalence.</p>
    <div class="row graph-control"><label for="graph-select">Start from</label><select id="graph-select">'''+options+'''</select></div>
    <article class="graph-panel"><h2 id="graph-title">Choose a starting point</h2><div id="graph-canvas"></div>
    <p id="graph-total" aria-live="polite"></p><ul id="graph-neighbors"></ul><a id="graph-read" href="/ideas/">Read the selected entry</a></article>
    <noscript><p>Graph exploration needs JavaScript. Connected reading links remain on individual entries.</p></noscript>'''

def timeline(docs, records):
    events=[
        ("c. 399 BCE","The trial of Socrates","Plato stages a defense of philosophical examination.","/ideas/apology/"),
        ("c. 300 BCE","The early Stoa","A school of philosophy takes shape in Athens.","/ideas/ancient-stoa/"),
        ("2nd century CE","Marcus Aurelius","Private reflections show Stoic practice in daily life.","/ideas/meditations/"),
        ("1690","Locke on personhood","Memory and consciousness become central to a debate about identity.","/ideas/john-locke/"),
        ("17th–18th centuries","The Enlightenment","A diverse movement reframes public reason, criticism and authority.","/ideas/enlightenment/"),
        ("19th century","Mirza Ghalib","Urdu and Persian ghazals preserve and transform a literary tradition.","/authors/mirza-ghalib/"),
        ("20th century","Existentialist traditions","Different writers reconsider freedom, responsibility and meaning.","/ideas/existentialist-tradition/"),
        ("20th century","Ahmad Faraz","The archive pairs romantic ghazals with nazms about speaking under pressure.","/poetry/ahmad-faraz/"),
    ]
    dated=[]
    for r in sorted((r for r in records if isinstance(r.get("year"),int)),key=lambda r:(r["year"],r["title"])):
        year=r["year"]
        period=f"{-year} BCE" if year<0 else str(year)
        dated.append((period,r["title"],snippet(r["description"]),"/ideas/"+r["id"]+"/"))
    links=''.join(f'<li><time>{esc(period)}</time><h2><a href="{esc(path)}">{esc(title)}</a></h2><p>{esc(note)}</p></li>'
                  for period,title,note,path in events if path in docs)
    readings=''.join(f'<li><time>{esc(period)}</time><h2><a href="{esc(path)}">{esc(title)}</a></h2><p>{esc(note)}</p></li>'
                     for period,title,note,path in dated if path in docs)
    return ('<p class="eyebrow">Guided discovery</p><h1>A timeline of ideas</h1><p>Selected milestones, not a single origin story. Follow each entry to its sources and related reading.</p>'
            '<h2>Historical landmarks</h2><ol class="timeline">'+links+'</ol><h2>Dated works and events</h2><ol class="timeline">'+readings+'</ol>')

def jsonl(docs):
    return "".join(json.dumps({k:v for k,v in d.items() if k!="text"},ensure_ascii=False)+"\n" for d in docs)
