"""Public metadata-only collection catalogue; pending texts remain private."""
import html,json,re
from pathlib import Path
PREFIX="https://www.rekhta.org/ghazals/"
def esc(v): return html.escape(str(v),quote=True)
def load(root):
    base=root/"data/poetry"
    snapshot=json.loads((base/"ingestion-snapshot.json").read_text(encoding="utf-8"))
    links=json.loads((base/"ingestion-source-links.json").read_text(encoding="utf-8"))
    poets=snapshot["poets"]
    names={r["poet"] for r in poets}
    if len(names)!=snapshot["poet_count"] or len(names)!=len(poets): raise ValueError("Invalid poet counts")
    if set(links)!={r["poet"] for r in poets if r["ghazals"]}: raise ValueError("Catalogue poet mismatch")
    for p in poets:
        if len(links.get(p["poet"],[]))!=p["ghazals"]: raise ValueError("Catalogue count mismatch")
    all_slugs=[s for group in links.values() for s in group]
    if len(set(all_slugs))!=len(all_slugs) or len(all_slugs)!=snapshot["ghazals"]: raise ValueError("Duplicate or missing links")
    if any(not re.fullmatch(r"[a-zA-Z0-9-]+-ghazals",s) for s in all_slugs): raise ValueError("Invalid ghazal slug")
    if sum(p["couplets"] for p in poets)!=snapshot["couplets"] or snapshot["ghazals"]+snapshot["couplets"]!=snapshot["records"]: raise ValueError("Snapshot record totals mismatch")
    for field in ("hindi","urdu","roman"):
        if sum(p[field] for p in poets)!=snapshot["ghazals_"+field]: raise ValueError("Script count mismatch")
    return snapshot,links
def label(slug):
    # Link-derived Roman text, not an editorial title or independently verified incipit.
    suffixes=("mirza-ghalib","akbar-allahabadi","allama-iqbal","altaf-hussain-hali","ameer-khusrau","bahadur-shah-zafar","dagh-dehlvi","jigar-moradabadi","meer-anees","mir-taqi-mir","meer-taqi-meer","nazm-tabaa-tabaaii","syed-ali-haider-taba-tabai","wali-mohammad-wali")
    s=slug.removesuffix("-ghazals")
    for suffix in suffixes:
        if s.endswith("-"+suffix):
            s=s[:-(len(suffix)+1)];break
    return s.replace("-"," ")
def render(root,write,page):
    data,links=load(root)
    fmt=lambda n:f"{n:,}"
    stats=[(data["records"],"संग्रहित प्रविष्टियाँ"),(data["ghazals"],"ग़ज़लों के मूल स्रोत लिंक"),(data["couplets"],"समीक्षा के लिए अलग शेर"),(data["poet_count"],"शायर")]
    body='<h1>विस्तारित शायरी संग्रह</h1><p>संग्रह की स्थिति: '+esc(data["date"])+'</p><div class="grid">'+''.join('<article class="card"><strong class="stat">'+fmt(n)+'</strong><p>'+esc(t)+'</p></article>' for n,t in stats)+'</div>'
    body+='<p class="notice">यह संग्रह-सूची है, प्रकाशित पूर्ण पाठ की संख्या नहीं। 625 ग़ज़लों के स्रोत लिंक उपलब्ध हैं। 8,544 स्वतंत्र शेरों के मूल रचना-स्रोत और प्रकाशन-अधिकार की जाँच बाकी है। अप्रमाणित पाठ, निजी टिप्पणियाँ और अर्थ प्रकाशित नहीं किए गए हैं।</p>'
    body+='<p><a href="/poetry/archive/">समीक्षित पूर्ण रचनाएँ</a> · <a href="#works">ग़ज़लें खोजें</a></p>'
    body+='<h2>भाषा और अर्थ की उपलब्धता (संग्रह में)</h2><div class="grid">'+''.join('<article class="card"><strong class="stat">'+fmt(data[k])+'</strong><p>'+esc(t)+'</p></article>' for k,t in [("ghazals_hindi","हिंदी लिप्यंतरण"),("ghazals_roman","रोमन उर्दू"),("ghazals_urdu","मूल उर्दू"),("draft_dictionary_occurrences","शब्दार्थ के प्रारूप मिलान")])+'</div><p>शब्दार्थ के प्रारूप संदर्भानुसार सत्यापित नहीं हैं।</p>'
    body+='<h2>शायरों के अनुसार संग्रह</h2><div class="table-scroll"><table><thead><tr><th>शायर</th><th>ग़ज़ल</th><th>शेर (समीक्षा शेष)</th></tr></thead><tbody>'
    for i,p in enumerate(data["poets"]):
        href="/poetry/sources/poet-"+str(i+1)+"/"
        name=esc(p["name_hi"])
        body+='<tr><td><a href="'+href+'">'+name+'</a></td><td>'+fmt(p["ghazals"])+'</td><td>'+fmt(p["couplets"])+'</td></tr>'
        rows=links.get(p["poet"],[])
        sub='<h1>'+name+'</h1><p>'+fmt(p["ghazals"])+' ग़ज़लों के स्रोत लिंक · '+fmt(p["couplets"])+' स्वतंत्र शेर (प्रकाशन समीक्षा शेष)</p><p><a href="/poetry/sources/">सभी शायर</a></p>'
        if rows:
            sub+='<p>लिंक से प्राप्त रोमन शीर्षक। मूल पाठ पढ़ने के लिए रेख़्ता का स्रोत खोलें।</p><label>खोजें <input id="query" type="search"></label><p id="results" aria-live="polite"></p><div class="grid">'+''.join(card(p,s) for s in rows)+'</div>'
        else: sub+='<p>इस शायर के शेर निजी समीक्षा संग्रह में हैं। व्यक्तिगत मूल रचना के लिंक की पुष्टि अभी बाकी है।</p>'
        write("poetry/sources/poet-"+str(i+1)+"/index.html",page(p["name_hi"],sub))
    body+='</tbody></table></div><h2 id="works">625 ग़ज़लों के मूल स्रोत</h2><p>नीचे के रोमन शीर्षक स्रोत लिंक से प्राप्त हैं; किसी लिंक के वर्तमान उपलब्ध होने की अलग से जाँच नहीं की गई है।</p><label>शायर या ग़ज़ल खोजें <input id="query" type="search" placeholder="जैसे: ग़ालिब या ishq"></label><p id="results" aria-live="polite"></p><div class="grid">'
    body+=''.join(card(p,s) for p in data["poets"] for s in links.get(p["poet"],[]))+'</div><h2>स्रोत और आभार</h2><ul>'+''.join('<li><a href="'+esc(s["url"])+'">'+esc(s["label"])+'</a></li>' for s in data["sources"])+'</ul>'
    write("poetry/sources/index.html",page("विस्तारित शायरी संग्रह",body))
    write("poetry/sources/collection.json",json.dumps(data,ensure_ascii=False,indent=2))
    return {"collected_records":data["records"],"source_links":data["ghazals"],"held_couplets":data["held_couplets"],"poets":data["poet_count"]}
def card(p,s):
    t=label(s)
    return '<article class="card" data-search="'+esc(" ".join([t,p["poet"],p["name_hi"],s]))+'"><a href="'+PREFIX+esc(s)+'">'+esc(t)+'</a><p>'+esc(p["name_hi"])+'</p><small>रेख़्ता पर मूल स्रोत</small></article>'
