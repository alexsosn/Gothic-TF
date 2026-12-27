"use strict";
const $ = id => document.getElementById(id);
let corpus = [], matches = [], offset = 0;
const pageSize = 50;
function options(id, values) {
  const el = $(id);
  const old = el.value;
  el.replaceChildren(new Option(id === "feature" ? "None" : "All", ""));
  for (const v of values) el.add(new Option(v,v));
  el.value = old;
}
const unique = xs => [...new Set(xs)];
function ref(t) {
  const m = /^(.*?)_(.*?)\.(.*)$/.exec(t.ref || "");
  return m ? m.slice(1) : ["","",""];
}
function chapters() {
  const selected = $("book").value;
  options("chapter", unique(corpus.flatMap(s=>s.tokens.filter(t=>!selected||ref(t)[0]===selected).map(t=>ref(t)[1]))));
}
function inspect(t,s) {
  const head = s.tokens.find(x=>t.heads.includes(x.id));
  const dependents = s.tokens.filter(x=>x.heads.includes(t.id));
  const fields = Object.entries(t).filter(([k])=>k!=="heads").map(([k,v])=>k+": "+v);
  fields.push("Head: "+(head?head.word+" ("+t.deprel+")":"ROOT"));
  fields.push("Dependents: "+dependents.map(x=>x.word+" ("+x.deprel+")").join(", "));
  $("detail").textContent=fields.join("\n");
}
function predicate(t) {
  const [book,chapter,verse]=ref(t);
  const q=$("query").value.trim().toLowerCase();
  const field=$("feature").value;
  return (!$("book").value||book===$("book").value)
    &&(!$("chapter").value||chapter===$("chapter").value)
    &&(!$("verse").value.trim()||verse===$("verse").value.trim())
    &&(!q||[t.word,t.lemma,t.g_word_utf8,t.lex_utf8].some(v=>String(v||"").toLowerCase().includes(q)))
    &&(!$("pos").value||t.upos===$("pos").value)
    &&(!field||String(t[field]??"") === $("value").value.trim());
}
function render() {
  for (const s of matches.slice(offset,offset+pageSize)) {
    const article=document.createElement("article");
    const label=document.createElement("small");
    label.textContent=unique(s.tokens.map(t=>t.ref)).join(" · ")+" — "+s.id;
    article.append(label,document.createElement("br"));
    for (const t of s.tokens) {
      const button=document.createElement("button");
      button.type="button";button.className="token";
      if (predicate(t)&&($("query").value||$("pos").value||$("feature").value)) button.classList.add("hit");
      button.textContent=$("gothic").checked?t.g_word_utf8:t.word;
      button.title=t.lemma||"";
      button.addEventListener("click",()=>inspect(t,s));
      article.append(button);
    }
    $("results").append(article);
  }
  offset+=pageSize;
  $("more").hidden=offset>=matches.length;
}
function search() {
  matches=corpus.filter(s=>s.tokens.some(predicate));
  offset=0;$("results").replaceChildren();
  $("status").textContent=matches.length+" matching sentences";
  const p=new URLSearchParams();
  for(const id of ["book","chapter","verse","query","pos","feature","value"])if($(id).value)p.set(id,$(id).value);
  if(!$("gothic").checked)p.set("script","latin");
  history.replaceState(null,"",location.pathname+(p.size?"?"+p:""));
  render();
}
$("filters").addEventListener("submit",e=>{e.preventDefault();search();});
$("book").addEventListener("change",chapters);
$("more").addEventListener("click",render);
$("gothic").addEventListener("change",search);
fetch("corpus.json").then(r=>{if(!r.ok)throw Error(r.status);return r.json();}).then(data=>{
  corpus=data;
  const tokens=corpus.flatMap(s=>s.tokens);
  options("book",unique(tokens.map(t=>ref(t)[0])));
  options("pos",unique(tokens.map(t=>t.upos).filter(Boolean)).sort());
  options("feature",unique(tokens.flatMap(t=>Object.keys(t).filter(k=>k.startsWith("morph_")||["sp","gn","nu","ps","vt"].includes(k)))).sort());
  const p=new URLSearchParams(location.search);
  $("book").value=p.get("book")||"";chapters();
  for(const id of ["chapter","verse","query","pos","feature","value"])$(id).value=p.get(id)||"";
  $("gothic").checked=p.get("script")!=="latin";
  search();
}).catch(e=>{$("status").textContent="Unable to load corpus: "+e.message;});
