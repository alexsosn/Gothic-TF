"use strict";
(function(root){
 const tokenize=s=>String(s??"").normalize("NFC").toLowerCase().match(/[\p{L}\p{M}]+/gu)||[];
 function build(documents){
  const df=new Map(),counts=documents.map(d=>{
   const m=new Map();for(const t of tokenize(d.text))m.set(t,(m.get(t)||0)+1);
   for(const t of m.keys())df.set(t,(df.get(t)||0)+1);return m;
  });
  const idf=t=>Math.log((1+documents.length)/(1+(df.get(t)||0)))+1;
  function vector(m){
   const v=new Map([...m].filter(([t])=>df.has(t)).map(([t,n])=>[t,(1+Math.log(n))*idf(t)]));
   const norm=Math.hypot(...v.values());if(norm)for(const [t,w] of v)v.set(t,w/norm);return v;
  }
  const vectors=counts.map(vector),ids=documents.map(d=>d.id);
  function rank(q,exclude){
   return vectors.map((v,i)=>({id:ids[i],score:[...q].reduce((s,[t,w])=>s+w*(v.get(t)||0),0)}))
    .filter(x=>x.id!==exclude&&x.score>0).sort((a,b)=>b.score-a.score||a.id.localeCompare(b.id));
  }
  return {search(query){const m=new Map();for(const t of tokenize(query))m.set(t,(m.get(t)||0)+1);return rank(vector(m));},
   related(id){const i=ids.indexOf(id);return i<0?[]:rank(vectors[i],id);}};
 }
 const api={build,tokenize};if(typeof module!=="undefined")module.exports=api;else root.DictionaryRanking=api;
})(globalThis);
