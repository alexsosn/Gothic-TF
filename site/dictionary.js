"use strict";
const WulfilaDictionary=(()=>{
 let data=null,entries=[],matches=[],offset=0,index=null,ranking=null,entryGeneration=0,loading=null,englishRanking=null;
 const occurrenceCache=new Map();
 const normalize=s=>String(s??"").normalize("NFC").toLocaleLowerCase();
 const text=n=>(n.text||"")+n.children.map(c=>text(c)+(c.tail||"")).join("");
 const head=n=>n.children.find(c=>["form","headword","orth","lemma"].includes(c.tag));
 async function load(){
  if(loading)return loading;
  loading=(async()=>{
   $("dict-status").textContent="Loading Project Wulfila lexicon…";
   [data,index]=await Promise.all([WulfilaSource.lexical(),fetchJSON("wulfila-source/dictionary-index.json")]);
   if(Object.keys(index).length!==3655||Object.keys(data.lexemes).some(id=>!index[id]))throw Error("Invalid dictionary index");
   entries=Object.entries(data.lexemes).map(([id,l])=>({id,l,head:l.headword||(head(l.record)?text(head(l.record)).trim():id),gloss:l.dictionary.map(text).join(" ")})).sort((a,b)=>a.head.localeCompare(b.head,"de"));
   const english=await GothicEnglish.load();
   for(const e of entries)e.english=GothicEnglish.candidates(english,e.head).rows;
   ranking=DictionaryRanking.build(entries.map(e=>({id:e.id,text:e.gloss})));
   englishRanking=DictionaryRanking.build(entries.map(e=>({id:e.id,text:GothicEnglish.glosses(e.english).join(" ")})));
   for(const pos of [...new Set(entries.flatMap(e=>e.l.pos))].sort())$("dict-pos").add(new Option(pos,pos));
   for(const letter of [...new Set(entries.map(e=>normalize(e.head).slice(0,1)))].filter(Boolean).sort())$("dict-letter").add(new Option(letter,letter));
  })().catch(e=>{loading=null;throw e;});
  return loading;
 }
 function loadOccurrences(id){
  if(!index[id].count)return Promise.resolve([]);
  if(!occurrenceCache.has(id))occurrenceCache.set(id,fetchJSON("wulfila-source/occurrences/"+encodeURIComponent(id)+".json").then(rows=>{if(rows.length!==index[id].count)throw Error("Occurrence count mismatch");return rows;}).catch(e=>{occurrenceCache.delete(id);throw e;}));
  return occurrenceCache.get(id);
 }
 function render(){
  const target=$("dict-results");
  for(const e of matches.slice(offset,offset+30)){
   const a=element("article","",target);
   const b=element("button",bothScripts(e.head)+" · "+e.id,a);b.type="button";b.onclick=()=>open(e.id);
   element("p",e.l.pos.join(", ")+" · "+index[e.id].count+" candidate token occurrences",a);
   if(e.score!==undefined)element("small","Text similarity: "+e.score.toFixed(3),a);
   const glosses=GothicEnglish.glosses(e.english).slice(0,4);
   if(glosses.length)element("p","English: "+glosses.join("; "),a);
   if(e.gloss.trim())element("p","German: "+e.gloss.trim().slice(0,200),a);
  }
  offset+=30;$("dict-more").hidden=offset>=matches.length;
 }
 async function open(id){
  const generation=++entryGeneration;
  try{
   await load();
   const e=entries.find(x=>x.id===id);if(!e)return;
   if(generation!==entryGeneration)return;
   const panel=$("dict-entry");panel.replaceChildren();
   element("h3",bothScripts(e.head)+" · "+e.id,panel);
   element("p",e.l.pos.join(", "),panel);
   const metadata=element("details","",panel);element("summary","Source lexical metadata",metadata);element("p",text(e.l.record),metadata);
   if(e.english.length)GothicEnglish.render(panel,e.english,false);
   if(e.l.dictionary.length)element("h4","Streitberg — German dictionary",panel);
   for(const d of e.l.dictionary)element("p",text(d),panel);
   const related=ranking.related(id).slice(0,8);
   if(related.length){
    element("h4","Related dictionary text (TF-IDF)",panel);
    for(const hit of related){const e=entries.find(x=>x.id===hit.id);const b=element("button",bothScripts(e.head)+" · "+hit.score.toFixed(3),panel);b.type="button";b.onclick=()=>open(hit.id);}
   }
   element("h4",index[id].count+" candidate token occurrences",panel);
   const records=await loadOccurrences(id);
   if(generation!==entryGeneration)return;
   const ids=records.map(r=>r.id),byId=new Map(records.map(r=>[r.id,r]));
   const details=element("details","",panel);element("summary","Source token IDs",details);
   element("p",ids.join(", "),details);

   const [a]=await Promise.all([alignmentData(),ensureFullCorpus()]);
   if(generation!==entryGeneration)return;
   const m={links:Object.fromEntries(Object.entries(a.wulfila||{}).filter(([slot,l])=>{const t=byId.get(l.word);return t&&t.segment===l.segment&&t.witness===l.witness;}))};
   if(m){
    const wanted=new Set(ids),slots=new Set(Object.entries(m.links).filter(([k,v])=>wanted.has(v.word)).map(([k])=>Number(k)));
    const hits=corpus.flatMap(s=>s.tokens.filter(t=>slots.has(t.id)).map(t=>({t,s})));
    const byWord=new Map();
    for(const {t,s} of hits){const key=m.links[String(t.id)].word;if(!byWord.has(key))byWord.set(key,[]);byWord.get(key).push({t,s});}
    element("p",byWord.size+" of "+ids.length+" source occurrences linked to UD; "+hits.length+" UD slots.",panel);
    const list=element("div","",panel);list.className="dict-concordance";
    let cursor=0;
    const more=element("button","More occurrences",panel);more.type="button";
    function batch(){
     for(const key of ids.slice(cursor,cursor+20)){
      const row=element("article","",list),source=byId.get(key),linked=byWord.get(key)||[];
      const first=linked[0];
      if(first){
       const {t,s}=first,[book,ch,v]=ref(t);
       const link=element("a",t.ref,row);link.href="?"+new URLSearchParams({mode:"parallel",book,chapter:ch,verse:v,slot:t.id});
       const line=element("p","",row);line.className="concordance-context";
       const i=s.tokens.indexOf(t),selected=new Set(linked.map(x=>x.t.id));
       for(const token of s.tokens.slice(Math.max(0,i-5),i+6)){element(selected.has(token.id)?"mark":"span",script(token),line);line.append(document.createTextNode(" "));}
      }else{element("strong",bothScripts(source.form),row);element("p",[source.book,source.segment,source.witness].filter(Boolean).join(" · ")+" — no UD correspondence",row);}
      element("small",source.witness+" · "+(source.ambiguous?"ambiguous lemma candidates":"source lemma candidate"),row);
     }
     cursor+=20;more.hidden=cursor>=ids.length;
    }
    more.onclick=batch;batch();
   }
  }catch(e){$("dict-status").textContent=e.message;}
 }
 async function search(){
  try{
   await load();
   const q=normalize($("dict-query").value.trim()),where=$("dict-field").value,pos=$("dict-pos").value,letter=$("dict-letter").value;
   const method=$("dict-method").value,raw=$("dict-query").value.trim();
   const base=entries.filter(e=>(!pos||e.l.pos.includes(pos))&&(!letter||normalize(e.head).startsWith(letter)));
   const field=e=>where==="english"?GothicEnglish.glosses(e.english):where==="gloss"?[e.gloss]:where==="id"?[e.id]:where==="word"?index[e.id].forms.flatMap(f=>[f,gothicForm(f)]):[e.head,gothicForm(e.head)];
   if(method==="ranked"&&raw){
    const lookup=new Map(base.map(e=>[e.id,e]));
    matches=(where==="english"?englishRanking:ranking).search(raw).filter(x=>lookup.has(x.id)).map(x=>({...lookup.get(x.id),score:x.score}));
   }else if(method==="regex"&&raw){
    const pattern=new RegExp(raw,"iu");matches=base.filter(e=>field(e).some(v=>pattern.test(v)));
   }else matches=base.filter(e=>!q||field(e).some(v=>method==="exact"?normalize(v)===q:normalize(v).includes(q)));
   $("dict-status").textContent=matches.length+" lexemes";$("dict-results").replaceChildren();offset=0;render();
  }catch(e){$("dict-status").textContent=e.message;}
 }
 function syncMethod(){const ranked=$("dict-method").querySelector('option[value="ranked"]');ranked.disabled=!["gloss","english"].includes($("dict-field").value);if(ranked.disabled&&$("dict-method").value==="ranked")$("dict-method").value="exact";}
 $("dict-field").addEventListener("change",syncMethod);syncMethod();
 $("dict-form").addEventListener("submit",e=>{e.preventDefault();search();});
 $("dict-more").onclick=render;
 $("dict-random").onclick=async()=>{try{await load();if(entries.length)open(entries[Math.floor(Math.random()*entries.length)].id);}catch(e){$("dict-status").textContent=e.message;}};
 return {search,open};
})();
