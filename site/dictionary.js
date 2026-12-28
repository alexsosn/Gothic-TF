"use strict";
const WulfilaDictionary=(()=>{
 let data=null,entries=[],matches=[],offset=0,index=null,ranking=null,entryGeneration=0,loading=null,englishRanking=null;
 const occurrenceCache=new Map(),contextCache=new Map();
 let concordanceIndex, searchGeneration=0;
 const routeFields=['dict-query','dict-field','dict-method','dict-pos','dict-letter'];
 function writeRoute(id,replace=false){
  if(mode!=='dictionary')return;
  const p=new URLSearchParams({mode:'dictionary'});
  for(const key of routeFields)if($(key).value)p.set(key,$(key).value);
  if(id)p.set('entry',id);
  GothicRouter.write('?'+p,{replace});
 }
 const normalize=s=>String(s??"").normalize("NFC").toLocaleLowerCase();
 const text=n=>(n.text||"")+n.children.map(c=>text(c)+(c.tail||"")).join("");
 const head=n=>n.children.find(c=>["form","headword","orth","lemma"].includes(c.tag));
 async function load(){
  if(loading)return loading;
  loading=(async()=>{
   $("dict-status").textContent="Loading Project Wulfila lexicon…";
   [data,index,concordanceIndex]=await Promise.all([WulfilaSource.lexical(),fetchJSON("wulfila-source/dictionary-index.json"),fetchJSON("wulfila-source/concordance-index.json")]);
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
 async function open(id,{replace=false}={}){
  const generation=++entryGeneration;
  try{
   await load();
   const e=entries.find(x=>x.id===id);if(!e)return;
   if(generation!==entryGeneration||mode!=='dictionary')return;
   writeRoute(id,replace);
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

   const expected=concordanceIndex.lemmas[id]||0;
   if(expected&&!contextCache.has(id))contextCache.set(id,fetchJSON("ud-contexts/"+encodeURIComponent(id)+".json").catch(e=>{contextCache.delete(id);throw e;}));
   const contexts=expected?await contextCache.get(id):{};
   if(generation!==entryGeneration)return;
   if(Object.keys(contexts).length!==expected||Object.keys(contexts).some(k=>!byId.has(k)))throw Error("Concordance index mismatch");
   const byWord=new Map(Object.entries(contexts));
   {
    const slots=Object.values(contexts).reduce((n,rows)=>n+rows.length,0);
    element("p",byWord.size+" of "+ids.length+" source occurrences linked to UD; "+slots+" UD slots.",panel);
    const list=element("div","",panel);list.className="dict-concordance";
    let cursor=0;
    const more=element("button","More occurrences",panel);more.type="button";
    function batch(){
     for(const key of ids.slice(cursor,cursor+20)){
      const row=element("article","",list),source=byId.get(key),linked=byWord.get(key)||[];
      const first=linked[0];
      if(first){
       const t=first,[book,ch,v]=ref(t);
       const link=element("a",t.ref,row);link.href="?"+new URLSearchParams({mode:"parallel",book,chapter:ch,verse:v,slot:t.id});
       const line=element("p","",row);line.className="concordance-context";
       const selected=new Set(linked.map(x=>x.id));
       for(const token of t.context){element(selected.has(token.id)?"mark":"span",script(token),line);line.append(document.createTextNode(" "));}
      }else{element("strong",bothScripts(source.form),row);element("p",[source.book,source.segment,source.witness].filter(Boolean).join(" · ")+" — no UD correspondence",row);}
      if(source.witness||source.ambiguous)element("small",[source.witness,source.ambiguous?"ambiguous lemma candidates":""].filter(Boolean).join(" · "),row);
     }
     cursor+=20;more.hidden=cursor>=ids.length;
    }
    more.onclick=batch;batch();
   }
  }catch(e){$("dict-status").textContent=e.message;}
 }
 async function search({replace=false,entry=null}={}){
  const serial=++searchGeneration;
  ++entryGeneration;
  try{
   await load();
   if(serial!==searchGeneration||mode!=='dictionary')return;
   writeRoute(entry,replace);
   $('dict-entry').replaceChildren();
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
   if(entry)await open(entry,{replace:true});
  }catch(e){$("dict-status").textContent=e.message;}
 }
 function syncMethod(){const ranked=$("dict-method").querySelector('option[value="ranked"]');ranked.disabled=!["gloss","english"].includes($("dict-field").value);if(ranked.disabled&&$("dict-method").value==="ranked")$("dict-method").value="exact";}
 $("dict-field").addEventListener("change",syncMethod);syncMethod();
 $("dict-form").addEventListener("submit",e=>{e.preventDefault();search();});
 $("dict-more").onclick=render;
 $("dict-random").onclick=async()=>{try{await load();if(entries.length)open(entries[Math.floor(Math.random()*entries.length)].id);}catch(e){$("dict-status").textContent=e.message;}};
 async function restore(){
  const p=new URLSearchParams(location.search);
  await load();
  for(const key of routeFields)if(p.has(key))$(key).value=p.get(key);
  syncMethod();
  await search({replace:true,entry:p.get('entry')});
 }
 return {search,open,restore};
})();
