"use strict";
const ReverseSearch=(()=>{
 const fields=["pos","case","gender","number","person","tense","voice","mood","degree"];
 let index=null,rows=[],shown=0,request=0;
 const norm=EditionAlignment.normalize;
 async function prepare(){
  if(index)return index;
  const [a,m]=await Promise.all([alignmentData(),morphData()]);
  const reverse=new Map();
  for(const [id,l] of Object.entries(a.links)){
   const k=l.ref.join(":")+":"+l.greek_id;
   if(!reverse.has(k))reverse.set(k,[]);
   reverse.get(k).push(Number(id));
  }
  const slots=new Map(corpus.flatMap(s=>s.tokens.map(t=>[t.id,{t,s}])));
  const records=[];
  for(const [ref,words] of m){
   const context=a.verses[ref]||[];
   if(!context.length)continue;
   const byWord=new Map();
   for(const p of EditionAlignment.align(context,words)){
    for(const id of reverse.get(ref+":"+context[p.i].id)||[]){
     if(!slots.has(id))continue;
     if(!byWord.has(p.j))byWord.set(p.j,[]);
     byWord.get(p.j).push({...slots.get(id),status:p.status});
    }
   }
   words.forEach((w,j)=>records.push({ref,w,links:byWord.get(j)||[]}));
  }
  for(const f of fields){
   const sel=$("gr-"+f);
   for(const val of [...new Set(records.map(r=>r.w["morph_"+f]).filter(Boolean))].sort())sel.add(new Option(val.replaceAll("_"," "),val));
  }
  index=records;return index;
 }
 function render(){
  const panel=$("reverse-results");
  for(const r of rows.slice(shown,shown+40)){
   const article=element("article","",panel);
   element("small",r.ref,article);
   const p=element("p",r.w.word+" · "+r.w.lemma,article);p.lang="grc";
   for(const l of r.links){
    const b=element("button",script(l.t)+" · "+l.t.upos+" · "+l.status.replaceAll("_"," "),article);
    b.type="button";b.onclick=()=>inspect(l.t,l.s);
   }
   if(!r.links.length)element("p","No eligible Gothic candidate",article);
  }
  shown=Math.min(shown+40,rows.length);$("reverse-more").hidden=shown>=rows.length;
 }
 async function search(){
  const serial=++request;
  $("reverse-status").textContent="Preparing verse-local alignment…";
  try{
   const records=await prepare();if(serial!==request)return;
   const lemma=norm($("gr-lemma").value.trim()),filters=fields.map(f=>[f,$("gr-"+f).value]).filter(x=>x[1]);
   const allowed=$("gr-confidence").value;
   if(!lemma&&!filters.length){$("reverse-status").textContent="Specify a Greek lemma or grammatical category.";rows=[];$("reverse-results").replaceChildren();$("reverse-summary").replaceChildren();$("reverse-more").hidden=true;return;}
   rows=records.filter(r=>(!lemma||norm(r.w.lemma)===lemma)&&filters.every(([f,v])=>r.w["morph_"+f]===v)).map(r=>({...r,links:r.links.filter(l=>allowed==="all"||l.status===allowed)}));
   const counts=new Map(),statuses=new Map();
   let aligned=0,pairs=0;
   for(const r of rows){
    if(r.links.length)aligned++;
    for(const l of r.links){
     pairs++;
     const key=[l.t.upos,l.t.morph_Tense,l.t.morph_Mood,l.t.morph_VerbForm].map(x=>x||"—").join(" / ");
     counts.set(key,(counts.get(key)||0)+1);statuses.set(l.status,(statuses.get(l.status)||0)+1);
    }
   }
   $("reverse-status").textContent=rows.length+" Greek tokens in shared PROIEL verses; "+aligned+" with eligible Gothic candidates; "+pairs+" candidate pairs.";
   const summary=$("reverse-summary");summary.replaceChildren();
   element("p","Candidate pairs by Gothic POS / tense / mood / verb form (not unique translations):",summary);
   const list=element("ul","",summary);
   for(const [k,v] of [...counts].sort((a,b)=>b[1]-a[1]))element("li",k+": "+v,list);
   element("p",[...statuses].map(([k,v])=>k+": "+v).join(" · "),summary);
   shown=0;$("reverse-results").replaceChildren();render();
  }catch(e){if(serial===request)$("reverse-status").textContent="Reverse search unavailable: "+e.message;}
 }
 $("reverse-form").addEventListener("submit",e=>{e.preventDefault();search();});
 $("reverse-load").onclick=()=>prepare().then(()=>{$("reverse-load").hidden=true;$("reverse-status").textContent="Greek filters ready.";}).catch(e=>{$("reverse-status").textContent=e.message;});
 $("reverse-more").onclick=render;
 return {search};
})();
