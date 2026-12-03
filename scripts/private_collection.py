"""Static shell for a browser-local reader. No corpus is bundled or uploaded."""
BODY = """
<h1>निजी कविता संग्रह</h1>
<p class="notice">सिर्फ़ निजी अध्ययन और समीक्षा के लिए। लंबित रचनाएँ, प्रकाशन-रोक और अप्रमाणित शब्दार्थ सार्वजनिक संग्रह में नहीं जोड़े जाते। चुनी हुई फ़ाइल आपके ब्राउज़र में ही पढ़ी जाती है।</p>
<section class="card"><label for="private-file">AirArchives-private-reader ZIP या उसकी data.js फ़ाइल चुनें</label><input id="private-file" type="file" accept=".zip,.js"><p id="private-status" role="status">अभी कोई फ़ाइल नहीं चुनी गई है।</p></section>
<section id="private-catalog" hidden><div class="row"><label>खोजें <input id="private-q" type="search"></label><label>शायर <select id="private-poet"><option value="">सभी</option></select></label><label>प्रकार <select id="private-kind"><option value="">सभी</option><option value="ghazal">ग़ज़ल</option><option value="shayari">शेर</option></select></label></div><p id="private-count"></p><div id="private-cards" class="grid"></div><div class="row"><button id="private-prev">पिछला</button><span id="private-page"></span><button id="private-next">अगला</button></div></section>
<section id="private-read" hidden><button id="private-back">← सूची</button><h2 id="private-title"></h2><p id="private-credit"></p><p id="private-hold" class="notice" hidden></p><div id="private-scripts" class="row"></div><article id="private-verse" class="verse-line" style="white-space:pre-wrap;text-align:center"></article><aside id="private-gloss" hidden><button id="private-close">बंद करें</button><h3 id="private-word"></h3><p>शब्दकोश के संभावित अर्थ · संदर्भ की समीक्षा बाकी है।</p><div id="private-defs"></div></aside><p id="private-source"></p></section>
<p><a href="/poetry/">← सार्वजनिक कविता संग्रह</a></p>
<script src="/assets/private-collection.js" defer></script>
"""
JS = r'''
"use strict";
(()=>{
const $=id=>document.getElementById("private-"+id);
const el=(tag,t)=>{let e=document.createElement(tag);if(t!==undefined)e.textContent=String(t);return e};
const norm=s=>String(s||"").normalize("NFKC").toLowerCase().replace(/[\u064b-\u065f\u0670\u0640]/g,"");
let records=[],senses={},search=[],filtered=[],page=0,current=null;
const size=36, CAP=48*1024*1024;
function safeLink(url,label){let a=el("a",label);try{let u=new URL(url);if(u.protocol==="https:"&&!u.username&&!u.password){a.href=u.href;a.rel="noreferrer noopener"}}catch(e){}return a}
async function readBundle(file){
 if(file.size>CAP)throw Error("File too large for the private reader");
 if(!file.name.toLowerCase().endsWith(".zip"))return file.text();
 const buf=await file.arrayBuffer(),v=new DataView(buf),b=new Uint8Array(buf);
 let e=-1;for(let i=b.length-22;i>=Math.max(0,b.length-65557);i--){if(v.getUint32(i,true)===0x06054b50&&i+22+v.getUint16(i+20,true)===b.length){e=i;break}}
 if(e<0||v.getUint16(e+4,true)||v.getUint16(e+6,true))throw Error("Unsupported ZIP");
 let n=v.getUint16(e+10,true),p=v.getUint32(e+16,true);if(n>100)throw Error("Too many files");
 const decoder=new TextDecoder("utf-8",{fatal:true});
 let found=null;
 for(let i=0;i<n;i++){
  if(p+46>e||v.getUint32(p,true)!==0x02014b50)throw Error("Invalid ZIP directory");
  let flags=v.getUint16(p+8,true),method=v.getUint16(p+10,true),compressed=v.getUint32(p+20,true),plain=v.getUint32(p+24,true),nl=v.getUint16(p+28,true),extra=v.getUint16(p+30,true),comment=v.getUint16(p+32,true),off=v.getUint32(p+42,true);
  if(p+46+nl+extra+comment>e)throw Error("Invalid ZIP entry");
  let name=decoder.decode(b.subarray(p+46,p+46+nl));
  if(name==="data.js"){
   if(found||flags&1||plain>CAP||compressed>CAP||off+30>p||v.getUint32(off,true)!==0x04034b50)throw Error("Unsupported data.js entry");
   let start=off+30+v.getUint16(off+26,true)+v.getUint16(off+28,true);if(start+compressed>p)throw Error("Invalid ZIP data");
   found={method,plain,bytes:b.subarray(start,start+compressed)};
  }
  p+=46+nl+extra+comment;
 }
 if(!found)throw Error("Choose AirArchives-private-reader ZIP, not the raw review export.");
 let bytes=found.bytes;
 if(found.method===8){
  if(typeof DecompressionStream==="undefined")throw Error("Extract the ZIP and choose data.js on this browser.");
  let reader=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader(),chunks=[],total=0;
  try{for(;;){let x=await reader.read();if(x.done)break;total+=x.value.length;if(total>CAP||total>found.plain){await reader.cancel();throw Error("ZIP exceeds declared size")}chunks.push(x.value)}}finally{reader.releaseLock()}
  bytes=new Uint8Array(total);let off=0;for(let chunk of chunks){bytes.set(chunk,off);off+=chunk.length}
 }else if(found.method!==0)throw Error("Unsupported compression");
 if(bytes.length!==found.plain)throw Error("ZIP size mismatch");
 return decoder.decode(bytes);
}
function render(){let cards=$("cards");cards.replaceChildren();for(let i of filtered.slice(page*size,(page+1)*size)){let r=records[i],b=el("button");b.className="card";b.append(el("strong",r.title),el("p",r.poet),el("small",r.publication_hold?"प्रकाशन रोक":"समीक्षा शेष"));b.onclick=()=>open(i);cards.append(b)}$("count").textContent=filtered.length.toLocaleString("en-IN")+" प्रविष्टियाँ";$("page").textContent=(page+1)+" / "+Math.max(1,Math.ceil(filtered.length/size));$("prev").disabled=!page;$("next").disabled=(page+1)*size>=filtered.length}
function filter(){let q=norm($("q").value.trim());filtered=records.map((r,i)=>i).filter(i=>(!$("poet").value||records[i].poet===$("poet").value)&&(!$("kind").value||records[i].kind===$("kind").value)&&(!q||search[i].includes(q)));page=0;render()}
function meaning(h){$("word").textContent=h[5];let box=$("defs");box.replaceChildren();let list=Object.hasOwn(senses,h[6])?senses[h[6]]:[];if(Array.isArray(list))for(let s of list){let row=el("div");if(s.hindi)row.append(el("p",s.hindi));if(s.english)row.append(el("p",s.english));row.append(el("small",s.credit||""),safeLink(s.source_url," · स्रोत"));box.append(row,el("hr"))}$("gloss").hidden=false;$("gloss").scrollIntoView({block:"nearest"})}
function verse(k){let v=$("verse");v.replaceChildren();v.dir=k==="urdu"?"rtl":"ltr";$("gloss").hidden=true;let hits=new Map();for(let h of current.hits||[]){if(Array.isArray(h)&&h[0]===k&&h[2]===0){if(!hits.has(h[1]))hits.set(h[1],[]);hits.get(h[1]).push(h)}}let lines=String(current[k]||"").split(/\r\n|\n|\r|\u0085|\u2028|\u2029/);lines.forEach((line,i)=>{let ar=Array.from(line),end=0;for(let h of (hits.get(i)||[]).sort((a,b)=>a[3]-b[3])){let start=h[3],stop=h[4];if(!Number.isInteger(start)||!Number.isInteger(stop)||start<end||stop<=start||stop>ar.length||ar.slice(start,stop).join("")!==h[5])continue;v.append(document.createTextNode(ar.slice(end,start).join("")));let b=el("button",h[5]);b.className="word";b.onclick=()=>meaning(h);v.append(b);end=stop}v.append(document.createTextNode(ar.slice(end).join("")+(i<lines.length-1?"\n":"")))})}
function open(i){current=records[i];$("catalog").hidden=true;$("read").hidden=false;$("title").textContent=current.title;$("credit").textContent=current.poet+" · निजी समीक्षा";$("hold").hidden=!current.publication_hold;$("hold").textContent=current.publication_hold||"";$("scripts").replaceChildren();let keys=["hindi","hinglish","urdu","english"].filter(k=>current[k]);if(!keys.length)keys=["text"];const names={hindi:"हिंदी",hinglish:"Roman Urdu",urdu:"उर्दू",english:"English",text:"मूल पाठ"};for(let k of keys){let b=el("button",names[k]);b.onclick=()=>verse(k);$("scripts").append(b)}$("source").replaceChildren(el("span",(current.attribution||"")+" · "),safeLink(current.source_url,"मूल स्रोत"));verse(keys[0]);window.scrollTo(0,0)}
$("file").onchange=async()=>{let f=$("file").files[0];if(!f)return;$("status").textContent="फ़ाइल पढ़ रहे हैं…";$("catalog").hidden=true;$("read").hidden=true;$("file").disabled=true;try{
 let raw=(await readBundle(f)).trim(),prefix="const AIR=";
 if(!raw.startsWith(prefix))throw Error("Invalid private reader data format");
 let data=JSON.parse(raw.slice(prefix.length).replace(/;\s*$/,""));
 if(!Array.isArray(data.records)||data.records.length>50000||!data.senses||typeof data.senses!=="object")throw Error("Invalid record structure");
 if(data.records.some(r=>!r||typeof r.title!=="string"||typeof r.poet!=="string"||r.hits&&!Array.isArray(r.hits)))throw Error("Invalid record");
 records=data.records;senses=data.senses;search=records.map(r=>norm([r.poet,r.title,r.hindi,r.hinglish,r.urdu,r.text].filter(Boolean).join(" ")));
 $("poet").replaceChildren(el("option","सभी"));$("poet").firstChild.value="";for(let p of [...new Set(records.map(r=>r.poet))].sort()){let o=el("option",p);o.value=p;$("poet").append(o)}
 $("q").value="";$("kind").value="";$("status").textContent=records.length.toLocaleString("en-IN")+" निजी प्रविष्टियाँ लोड हुईं। कोई अपलोड नहीं किया गया।";$("catalog").hidden=false;filter()
 }catch(e){records=[];senses={};search=[];$("status").textContent=String(e.message||e)}finally{$("file").disabled=false}};
$("prev").onclick=()=>{page--;render()};$("next").onclick=()=>{page++;render()};$("q").oninput=filter;$("poet").onchange=filter;$("kind").onchange=filter;$("back").onclick=()=>{$("catalog").hidden=false;$("read").hidden=true;$("gloss").hidden=true};$("close").onclick=()=>$("gloss").hidden=true;
})();
'''
def render(write,page):
    write("assets/private-collection.js",JS)
    write("poetry/private/index.html",page("निजी कविता संग्रह",BODY))
