"use strict";
const GothicEnglish=(()=>{
 let pending;
 const posMap={NOUN:["noun"],PROPN:["name","proper-noun"],VERB:["verb"],AUX:["verb"],ADJ:["adj"],ADV:["adv"],PRON:["pron"],DET:["det","pron"],ADP:["prep"],CCONJ:["conj"],SCONJ:["conj"],NUM:["num"],PART:["particle"],INTJ:["intj"]};
 function load(){if(!pending)pending=Promise.all([fetchJSON("wiktionary-glosses.json"),fetchJSON("wiktionary-forms.json"),fetchJSON("english-glossary.json")]).then(([d,f,h])=>({entries:d.entries,relations:f.relations,historical:h})).catch(e=>{pending=null;throw e;});return pending;}
 function candidates(data,lemma,upos,form){
  const key=s=>gothicForm(s).normalize("NFC").toLowerCase();
  const accepted=posMap[upos],rows=[],seenRows=new Set();
  for(const [input,origin] of [[lemma,"lemma"],[form,"surface form"]]){
   if(!input)continue;
   const queue=[{key:key(input),path:[]}],seen=new Set();
   for(let i=0;i<queue.length;i++){
    const current=queue[i];if(seen.has(current.key))continue;seen.add(current.key);
    for(const entry of data.entries[current.key]||[]){
     if(seenRows.has(entry))continue;
     seenRows.add(entry);rows.push({...entry,origin,path:current.path});
    }
    for(const edge of data.relations[current.key]||[]){
     if(!seen.has(edge.key))queue.push({key:edge.key,path:[...current.path,edge]});
    }
   }
  }
  const matched=accepted?rows.filter(e=>accepted.includes(e.pos)):[];
  const selected=matched.length?matched:rows;
  const historicalKey=s=>Array.from(String(s??"").normalize("NFD").toLowerCase()).map(c=>{const i=gothicLetters.indexOf(c);return i>=0?gothicAlphabet[i]:c;}).join("").replace(/[\p{M}*\-]/gu,"").trim();
  const historical=[],visited=new Set(),seenHistorical=new Set();
  for(const [input,origin] of [[lemma,"lemma"],[form,"surface form"]]){
   if(!input)continue;
   const queue=[{key:historicalKey(input),path:[]}];
   for(let i=0;i<queue.length;i++){
    const current=queue[i];if(visited.has(current.key))continue;visited.add(current.key);
    for(const entry of data.historical.entries[current.key]||[]){
     if(entry.reference)queue.push({key:historicalKey(entry.reference),path:[...current.path,{kind:"historical reference",target:entry.reference}]});
     if(entry.gloss&&!seenHistorical.has(entry)){
      seenHistorical.add(entry);
      historical.push({word:entry.headword,pos:entry.pos,senses:[{glosses:[entry.gloss]}],source:"braune-balg",sourceUrl:data.historical.source,sourceEntry:entry.entry,glossKind:entry.gloss_kind,origin,path:current.path});
     }
    }
   }
  }
  return {rows:[...selected,...historical],matched:matched.length>0};
 }
 function glosses(rows){return [...new Set(rows.flatMap(e=>e.senses.flatMap(s=>s.glosses||[])))];}
 function render(parent,rows,matched){
  if(!rows.length){element("p","English: no dictionary candidate",parent);return;}
  element("h4","English — Wiktionary / Braune–Balg (lexical candidates)",parent);
  for(const entry of rows){
   const historical=entry.source==="braune-balg";
   const line=element("p",(historical?"Braune–Balg · ":"Wiktionary · ")+entry.pos+" · "+glosses([entry]).join("; ")+(entry.path?.length?" — via "+entry.path.map(e=>e.kind+": "+e.target).join(" → "):entry.origin==="surface form"?" — surface-form candidate":""),parent);
   const a=element("a"," Source",line);a.href=historical?entry.sourceUrl:"https://en.wiktionary.org/wiki/"+encodeURIComponent(entry.word)+"#Gothic";a.target="_blank";a.rel="noopener noreferrer";
   if(historical){if(entry.glossKind)element("small",entry.glossKind,line);const detail=element("details","",parent);element("summary","Original historical entry",detail);element("p",entry.sourceEntry,detail);}
  }
  element("small","Wiktionary: CC BY-SA 4.0, Wiktextract / Kaikki.org. Braune–Balg (1895): historical public-domain text, Project Gutenberg. Candidate lexical meanings, not a contextual translation.",parent);
 }
 return {load,candidates,glosses,render};
})();
