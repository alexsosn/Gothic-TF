"use strict";
const ParallelReader=(()=>{
 let generation=0,selection=0;
 const canonical=t=>{const [b,c,v]=ref(t);return greekBooks[b]&&/^\d+$/.test(c)&&/^\d+$/.test(v)?[greekBooks[b],+c,+v].join(":"):null;};
 function groups(sentences){
  const m=new Map();
  for(const s of sentences)for(const t of s.tokens){
   if(!m.has(t.ref))m.set(t.ref,{id:t.ref,items:[]});
   m.get(t.ref).items.push({t,s});
  }
  return [...m.values()];
 }
 function clear(){
  document.querySelectorAll(".parallel-selected,.parallel-linked").forEach(n=>{n.classList.remove("parallel-selected","parallel-linked");n.setAttribute("aria-pressed","false");});
 }
 function mark(n,kind){n.classList.add(kind);n.setAttribute("aria-pressed","true");}
 function render(parent,group,{greek=true,hits=null}={}){
  const card=element("article","",parent);card.className="verse-pair";
  const first=group.items[0].t,[b,c,v]=ref(first),key=canonical(first);
  element("h3",(greekBooks[b]||b).replaceAll("_"," ")+" "+c+":"+v,card);
  const columns=element("div","",card);columns.className="verse-columns";
  const got=element("section","",columns),gr=element("section","",columns);
  element("h4","Gothic · UD / PROIEL",got);element("h4","Greek · MorphGNT SBLGNT",gr);
  if(!greek){gr.hidden=true;columns.style.gridTemplateColumns="minmax(0,1fr)";}
  const gt=element("div","",got),rt=element("div","Loading Greek…",gr);
  gt.className=rt.className="verse-text";rt.lang="grc";
  const notice=element("p","Select a word in either language.",card);notice.className="pair-notice";notice.setAttribute("role","status");
  const gb=new Map(),rb=new Map();let pairs=[],words=[],ready=false;
  for(const item of group.items){
   const {t,s}=item,btn=element("button",script(t),gt);btn.type="button";btn.className="token gothic-token";btn.dataset.slot=t.id;btn.setAttribute("aria-pressed","false");btn.title=t.lemma||"";
   if(hits?.has(t.id))btn.classList.add("hit");
   gb.set(t.id,btn);
   btn.onclick=()=>{const seq=++selection;clear();mark(btn,"parallel-selected");inspect(t,s);if(!greek)notice.textContent="Selected word: "+t.word;else if(ready)highlightGot(t.id);else notice.textContent="Loading word alignment…";active={seq,slot:t.id};};
  }
  let active=null;
  function highlightGot(id){
   const hits=pairs.filter(p=>p.slot===id);
   for(const p of hits)mark(rb.get(p.j),"parallel-linked");
   notice.textContent=hits.length?hits.map(p=>words[p.j].word+" · "+p.status.replaceAll("_"," ")).join(" | "):"No aligned Greek candidate in this verse.";
  }
  if(!greek){notice.textContent=hits?hits.size+" matching token(s)":"Select a word.";return;}
  if(!key){rt.textContent="No canonical Greek verse.";ready=true;return;}
  Promise.all([alignmentData(b),morphData(greekBooks[b])]).then(([a,m])=>{
   if(!card.isConnected)return;
   words=m.get(key)||[];rt.replaceChildren();
   const context=a.verses[key]||[];
   const byId=new Map(context.map((t,i)=>[t.id,i]));
   const aligned=EditionAlignment.align(context,words);
   for(const {t} of group.items){
    const l=a.links[String(t.id)];
    if(!l||l.ref.join(":")!==key)continue;
    for(const p of aligned)if(p.i===byId.get(l.greek_id))pairs.push({slot:t.id,j:p.j,status:p.status});
   }
   words.forEach((w,j)=>{
    const btn=element("button",w.text??w.word,rt);btn.type="button";btn.className="token greek-token";btn.dataset.ordinal=j+1;btn.title=w.lemma||"";btn.setAttribute("aria-pressed","false");rb.set(j,btn);
    btn.onclick=()=>{
     ++selection;clear();mark(btn,"parallel-selected");
     const hits=pairs.filter(p=>p.j===j);
     for(const p of hits)mark(gb.get(p.slot),"parallel-linked");
     selectedToken=null;
     openInspector(w.word,w.lemma,Object.entries(w).filter(([k])=>k.startsWith("morph_")).map(([k,v])=>k.slice(6)+": "+v));
     $("detail").textContent=[w.word+" · "+w.lemma,...Object.entries(w).filter(([k])=>k.startsWith("morph_")).map(([k,v])=>k.slice(6)+": "+v)].join("\n");
     $("lexemeLink").hidden=true;$("tree").textContent="Select a Gothic word to inspect its dependency tree.";
     $("manuscript-detail").replaceChildren();$("wulfila-lexical").replaceChildren();
     $("alignment-detail").textContent=hits.length?hits.map(p=>group.items.find(x=>x.t.id===p.slot).t.word+" · "+p.status.replaceAll("_"," ")).join("\n"):"No aligned Gothic candidate in this verse.";
     notice.textContent=hits.length?hits.length+" Gothic candidate(s). Select a highlighted word to inspect its syntax.":"No aligned Gothic candidate in this verse.";
    };
   });
   if(!words.length)rt.textContent="No MorphGNT verse available.";
   ready=true;if(active?.seq===selection)highlightGot(active.slot);
  }).catch(e=>{rt.textContent="Greek layer unavailable: "+e.message;notice.textContent="Word alignment unavailable.";});
 }
 return {groups,render,clear};
})();
