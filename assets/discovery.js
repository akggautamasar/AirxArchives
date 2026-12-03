(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const clean = (s) => s.normalize("NFKC").toLowerCase()
    .replace(/[\u064B-\u065F\u0670\u0640\u093c]/gu, "")
    .replace(/[يى]/gu, "ی").replace(/ك/gu, "ک")
    .replace(/\p{Script=Latin}\p{Mark}*/gu, c => c.normalize("NFD").replace(/\p{Mark}/gu, ""))
    .replace(/[क़ख़ग़ज़ड़ढ़फ़य़]/gu, c => ({'क़':'क','ख़':'ख','ग़':'ग','ज़':'ज','ड़':'ड','ढ़':'ढ','फ़':'फ','य़':'य'})[c])
    .replace(/[^\p{Letter}\p{Mark}\p{Number}]+/gu, " ").trim();
  const terms = new Map([
    ["mohabbat",["love","romance","मुहब्बत","मोहब्बत","प्रेम","محبت","عشق"]],
    ["separation",["जुदाई","विरह","बिछड़","judai","hijr","جدائی"]],
    ["loss",["दुख","ग़म","grief","sorrow","loss"]],
    ["desire",["इच्छा","ख्वाहिश","ख़्वाहिश","khwahish","khwaahish","desire","longing","yearning"]],
    ["faraz",["faraz","फ़राज़","फराज","فراز","ahmed faraz","ahmad faraz"]],
    ["ghalib",["ghalib","ग़ालिब","गालिब","غالب"]],
    ["poetry",["poetry","poem","shayari","शायरी","कविता","ग़ज़ल","गजल","ghazal","شاعری"]],
    ["memory",["memory","याद","स्मृति","recall"]],
    ["justice",["justice","fairness","न्याय","इंसाफ"]],
    ["mind",["mind","मन","mental"]],
  ].map(([k,values])=>[k,values.map(clean)]));
  const banned = new Set("about on of the a an how what why where is are and to in can meaning of i want me show find what the and or की का के में पर और क्या कैसे लिए".split(" ").map(clean));
  const tokens = (q) => clean(q).split(" ").filter(x => x && !banned.has(x)).slice(0,12);
  const alt = (x) => {
    for (const [k, values] of terms) if (k===x || values.includes(x)) return [...new Set([x,k,...values])];
    return [x];
  };
  const withinOne = (a,b) => {
    if (Math.abs(a.length-b.length)>1) return false;
    if (a.length>b.length) [a,b]=[b,a];
    for (let i=0,j=0,e=0;i<a.length && j<b.length;) {
      if (a[i]===b[j]) { i++; j++; continue; }
      if (++e>1) return false;
      if (a.length===b.length) i++;
      j++;
    }
    return true;
  };
  const safePath = p => typeof p==="string" && /^\/(?:[a-z0-9-]+\/)+$/.test(p);
  const nav = (path,text) => {const a=el("a",text);if(safePath(path))a.href=path;return a;};
  const getData = async (url) => {
    const response = await fetch(url);
    if (!response.ok) throw new Error("Unavailable");
    return response.json();
  };
  if(document.querySelector("[data-spotlight]")) (async()=>{
    try{
      const collection=await getData("/discovery/spotlight.json");
      const day=Math.floor(Date.now()/86400000);
      for(const card of document.querySelectorAll("[data-spotlight]")){
        const group=collection[card.dataset.spotlight];
        if(!Array.isArray(group)||!group.length)continue;
        const d=group[day%group.length];
        if(!safePath(d.path))continue;
        const a=card.querySelector("h3 a"), p=card.querySelector("p");
        a.href=d.path;a.textContent=d.title;
        if(p)p.textContent=d.summary;
      }
    }catch(_){}
  })();
  if (document.querySelector("[data-discovery]")) (async () => {
    const q=$("query"), form=$("discovery-form"), results=$("discovery-results"), info=$("results"), more=$("discovery-more"), hist=$("discovery-history");
    const controls=[$("discovery-section"),$("discovery-lang"),$("discovery-availability")];
    const params=new URLSearchParams(location.search);
    q.value=params.get("q")?.slice(0,140)||"";
    for (const [i,k] of ["section","lang","availability"].entries()) controls[i].value=params.get(k)||"";
    let rows, found=[], shown=0, queryTimer;
    try { rows=(await getData("/discovery/search.json")).entries.filter(d=>safePath(d.path)); }
    catch (_) {info.textContent="The search index could not load. Try refreshing, or browse the archive from the navigation.";return;}
    const weight={readable:7,entry:4,source:1};
    rows=rows.map(d=>{
      const name=clean([d.title,...d.aliases].join(" "));
      return {...d,name,hay:clean([name,d.kind,d.summary,d.text,...d.langs].join(" ")),words:[...new Set(name.split(" "))]};
    });
    function score(d, words, phrase) {
      let s=weight[d.availability]||0;
      if (phrase && d.name===phrase) s+=32;
      else if (phrase && d.name.includes(phrase)) s+=20;
      let matched=0;
      for (const options of words) {
        const [word]=options;
        if (d.name.includes(word)) { s+=12; matched++; }
        else if (d.hay.includes(word)) { s+=6; matched++; }
        else if (options.slice(1).some(w=>d.hay.includes(w))) { s+=4; matched++; }
        else if (/^[a-z]{4,}$/.test(word) && d.words.some(w=>withinOne(word,w))) {s+=2;matched++;}
        else s-=3;
      }
      return words.length && matched<Math.ceil(words.length*.6)?-1:s;
    }
    function render() {
      const fragment=document.createDocumentFragment();
      for (const d of found.slice(shown,shown+24)) {
        const card=el("article",null,"card result-card");
        card.append(el("small",d.kind),el("h2",null,"result-title"));
        card.lastChild.append(nav(d.path,d.title));
        if(d.summary) card.append(el("p",d.summary));
        const status={readable:"Interactive word meanings",source:"Source link or reading guide",pending:"Hindi reading pending"}[d.availability];
        if(status) card.append(el("small",status,"muted"));
        fragment.append(card);
      }
      shown+=fragment.children.length;
      results.append(fragment);
      more.hidden=shown>=found.length;
    }
    function filter(update) {
      const phrase=clean(q.value), words=tokens(q.value).map(alt);
      found=rows.filter(d=>(!controls[0].value || String(d.section)===controls[0].value) &&
          (!controls[1].value || d.langs.includes(controls[1].value)) &&
          (!controls[2].value || d.availability===controls[2].value))
        .map(d=>[d,score(d,words,phrase)]).filter(([,s])=>s>=0)
        .sort((a,b)=>b[1]-a[1]||a[0].title.localeCompare(b[0].title)).map(([d])=>d);
      shown=0;results.replaceChildren();
      info.textContent=found.length?found.length+" results":"No results. Try fewer words or clear a filter.";
      render();
      if(update) {
        const query=new URLSearchParams();
        if(q.value.trim())query.set("q",q.value.trim());
        for (const [i,k] of ["section","lang","availability"].entries()) if(controls[i].value)query.set(k,controls[i].value);
        try{history.replaceState(null,"",location.pathname+(query.size?"?"+query:""));}catch(_){}
      }
    }
    function recent(add) {
      try {
        const old=JSON.parse(localStorage.getItem("air-search-history")||"[]");
        const q0=q.value.trim();
        const list=(Array.isArray(old)?old:[]).filter(x=>typeof x==="string").slice(0,6);
        const next=add&&q0 ? [q0,...list.filter(x=>x!==q0)].slice(0,6):list;
        if(add&&q0) localStorage.setItem("air-search-history",JSON.stringify(next));
        hist.replaceChildren();
        for(const item of next) {
          const btn=el("button",item);btn.type="button";
          btn.onclick=()=>{q.value=item;filter(true);q.focus();};hist.append(btn);
        }
      }catch(_){}
    }
    form.addEventListener("submit",e=>{e.preventDefault();clearTimeout(queryTimer);filter(true);recent(true);});
    q.addEventListener("input",()=>{clearTimeout(queryTimer);queryTimer=setTimeout(()=>filter(true),90);});
    controls.forEach(c=>c.addEventListener("change",()=>filter(true)));
    more.addEventListener("click",render);
    if(params.get("random")==="1") {
      const pool=rows.filter(d=>d.availability==="readable"||d.availability==="entry"&&d.path.startsWith("/ideas/"));
      if(pool.length) {location.replace(pool[Math.floor(Math.random()*pool.length)].path);return;}
    }
    filter(false);recent(false);
  })();
  if($("graph-select")) (async()=>{
    const select=$("graph-select"), info=$("graph-total"), list=$("graph-neighbors"), canvas=$("graph-canvas"), title=$("graph-title"), read=$("graph-read");
    let data;
    try{data=await getData("/discovery/graph.json");}
    catch(_){info.textContent="The graph could not load. Use the related links on individual entries.";return;}
    const by=new Map(data.nodes.filter(n=>safePath(n.path)).map(n=>[n.path,n]));
    const all = new Map();
    for(const e of data.edges) {
      if(!by.has(e.from)||!by.has(e.to))continue;
      for(const [path,other,reverse] of [[e.from,e.to,false],[e.to,e.from,true]]) {
        if(!all.has(path)) all.set(path,[]);
        all.get(path).push({other,label:e.label,reverse});
      }
    }
    const svgEl=(tag,attrs)=>{const n=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);return n;};
    function graph(path,update) {
      const node=by.get(path);if(!node)return;
      if(![...select.options].some(o=>o.value===path))select.add(new Option(node.title,path));
      select.value=path;title.textContent=node.title;read.href=path;
      const adjacent=(all.get(path)||[]).slice().sort((a,b)=>Number(a.label==="belongs to")-Number(b.label==="belongs to"));
      const shown=adjacent.slice(0,8);
      info.textContent=adjacent.length ? adjacent.length+" connections"+(adjacent.length>shown.length?"; "+shown.length+" shown on the diagram":"") : "No editorial connections yet.";
      list.replaceChildren();canvas.replaceChildren();
      const s=svgEl("svg",{viewBox:"0 0 560 236",role:"group","aria-label":"Connections for "+node.title});
      const cx=280,cy=118;
      shown.forEach(({other,label},i)=>{
        const theta=(i/shown.length)*Math.PI*2-Math.PI/2;
        const x=cx+190*Math.cos(theta),y=cy+85*Math.sin(theta);
        s.append(svgEl("line",{x1:cx,y1:cy,x2:x,y2:y,class:"graph-edge"}));
        const a=svgEl("a",{href:"/graph/?node="+encodeURIComponent(other),class:"graph-dot-link","aria-label":label+": "+by.get(other).title});
        a.onclick=e=>{e.preventDefault();graph(other,true);title.tabIndex=-1;title.focus();};
        a.append(svgEl("circle",{cx:x,cy:y,r:16,class:"graph-node"}));
        const n=svgEl("text",{x,y:y+4,"text-anchor":"middle",class:"graph-index"});n.textContent=String(i+1);a.append(n);s.append(a);
      });
      s.append(svgEl("circle",{cx,cy,r:23,class:"graph-center"}));
      canvas.append(s);
      adjacent.forEach(({other,label,reverse},i)=>{
        const item=el("li"), text=el("span",(i<8 ? String(i+1)+". " : "")+label+(reverse?" ← ":" → "));
        const btn=el("button","Explore");btn.type="button";btn.setAttribute("aria-label","Explore connections for "+by.get(other).title);
        btn.onclick=()=>{graph(other,true);title.tabIndex=-1;title.focus();};
        item.append(text,nav(other,by.get(other).title),btn);list.append(item);
      });
      if(update)try{history.replaceState(null,"","?node="+encodeURIComponent(path));}catch(_){}
    }
    select.addEventListener("change",()=>graph(select.value,true));
    const start=new URLSearchParams(location.search).get("node");
    graph(by.has(start)?start:"/poetry/ghalib-8b037f2243e27acd/",false);
  })();
})();
