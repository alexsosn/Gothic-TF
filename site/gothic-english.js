"use strict";
const GothicEnglish=(()=>{
 let pending;
 const posMap={NOUN:["noun"],PROPN:["name","proper-noun"],VERB:["verb"],AUX:["verb"],ADJ:["adj"],ADV:["adv"],PRON:["pron"],DET:["det","pron"],ADP:["prep"],CCONJ:["conj"],SCONJ:["conj"],NUM:["num"],PART:["particle"],INTJ:["intj"]};
 function load(){if(!pending)pending=fetchJSON("wiktionary-glosses.json").then(d=>d.entries).catch(e=>{pending=null;throw e;});return pending;}
 function candidates(entries,lemma,upos){
  const key=gothicForm(lemma).normalize("NFC").toLowerCase();
  const all=entries[key]||[];
  const accepted=posMap[upos],matched=accepted?all.filter(e=>accepted.includes(e.pos)):[];
  return {rows:matched.length?matched:all,matched:matched.length>0};
 }
 function glosses(rows){return [...new Set(rows.flatMap(e=>e.senses.flatMap(s=>s.glosses||[])))];}
 function render(parent,rows,matched){
  if(!rows.length){element("p","English (Wiktionary): no spelling match",parent);return;}
  element("h4","English — Wiktionary"+(matched?" (spelling + POS)":" (spelling candidates)"),parent);
  for(const entry of rows){
   const line=element("p",entry.pos+" · "+glosses([entry]).join("; "),parent);
   const a=element("a"," Source",line);a.href="https://en.wiktionary.org/wiki/"+encodeURIComponent(entry.word)+"#Gothic";a.target="_blank";a.rel="noopener noreferrer";
  }
  element("small","CC BY-SA 4.0 · Wiktionary contributors, Wiktextract / Kaikki.org. Candidate lexical meanings, not a contextual translation.",parent);
 }
 return {load,candidates,glosses,render};
})();
