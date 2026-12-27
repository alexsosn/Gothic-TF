"use strict";
const GothicEnglish=(()=>{
 let pending;
 const posMap={NOUN:["noun"],PROPN:["name","proper-noun"],VERB:["verb"],AUX:["verb"],ADJ:["adj"],ADV:["adv"],PRON:["pron"],DET:["det","pron"],ADP:["prep"],CCONJ:["conj"],SCONJ:["conj"],NUM:["num"],PART:["particle"],INTJ:["intj"]};
 function load(){if(!pending)pending=Promise.all([fetchJSON("wiktionary-glosses.json"),fetchJSON("wiktionary-forms.json")]).then(([d,f])=>({entries:d.entries,relations:f.relations})).catch(e=>{pending=null;throw e;});return pending;}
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
  return {rows:matched.length?matched:rows,matched:matched.length>0};
 }
 function glosses(rows){return [...new Set(rows.flatMap(e=>e.senses.flatMap(s=>s.glosses||[])))];}
 function render(parent,rows,matched){
  if(!rows.length){element("p","English (Wiktionary): no spelling match",parent);return;}
  element("h4","English — Wiktionary"+(matched?" (spelling + POS)":" (spelling candidates)"),parent);
  for(const entry of rows){
   const line=element("p",entry.pos+" · "+glosses([entry]).join("; ")+(entry.path?.length?" — via "+entry.path.map(e=>e.kind+": "+e.target).join(" → "):entry.origin==="surface form"?" — surface-form candidate":""),parent);
   const a=element("a"," Source",line);a.href="https://en.wiktionary.org/wiki/"+encodeURIComponent(entry.word)+"#Gothic";a.target="_blank";a.rel="noopener noreferrer";
  }
  element("small","CC BY-SA 4.0 · Wiktionary contributors, Wiktextract / Kaikki.org. Candidate lexical meanings, not a contextual translation.",parent);
 }
 return {load,candidates,glosses,render};
})();
