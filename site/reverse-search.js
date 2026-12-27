"use strict";
const ReverseSearch=(()=>{
 const fields=["pos","case","gender","number","person","tense","voice","mood","degree"];
 let index=null,rows=[],shown=0,request=0,preparing=null,viewRows=null;
 const gotFields={gpos:"upos",gtense:"morph_Tense",gmood:"morph_Mood",gverbform:"morph_VerbForm",gcase:"morph_Case",gnumber:"morph_Number",gvoice:"morph_Voice"};
 const keys=['lemma',...fields,'confidence',...Object.keys(gotFields),'gaxis','graxis'];
 const norm=EditionAlignment.normalize;
 async function prepare(){
  if(index)return index;
  if(!preparing)preparing=buildIndex().catch(e=>{preparing=null;throw e;});
  return preparing;
 }
 async function buildIndex(){
  if(!corpus.length)throw Error('Gothic corpus is still loading; retry after loading completes.');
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
     byWord.get(p.j).push({...slots.get(id),status:p.status,greek_id:context[p.i].id,gothic_id:a.links[String(id)].gothic_id});
    }
   }
   words.forEach((w,j)=>records.push({ref,ordinal:j+1,w,links:byWord.get(j)||[]}));
  }
  for(const f of fields){
   const sel=$("gr-"+f);
   for(const val of [...new Set(records.map(r=>r.w["morph_"+f]).filter(Boolean))].sort())sel.add(new Option(val.replaceAll("_"," "),val));
  }
  for(const [key,field] of Object.entries(gotFields)){
   const values=new Set([...slots.values()].map(x=>x.t[field]).filter(Boolean));
   for(const v of [...values].sort())$("gr-"+key).add(new Option(v,v));
  }
  index=records;return index;
 }
 function render(){
  const panel=$("reverse-results");
  const active=viewRows??rows;
  for(const r of active.slice(shown,shown+40)){
   const article=element("article","",panel);
   element("small",r.ref,article);
   const p=element("p",r.w.word+" · "+r.w.lemma,article);p.lang="grc";
   for(const l of r.links){
    const b=element("button",script(l.t)+" · "+l.t.upos+" · "+l.status.replaceAll("_"," "),article);
    b.type="button";b.onclick=()=>inspect(l.t,l.s);
   }
   if(!r.links.length)element("p","No eligible Gothic candidate",article);
  }
  shown=Math.min(shown+40,active.length);$("reverse-more").hidden=shown>=active.length;
 }
 async function search(){
  const serial=++request;
  viewRows=null;
  $('reverse-drill').textContent='';$('reverse-clear-drill').hidden=true;
  $('reverse-export').disabled=true;
  $("reverse-status").textContent="Preparing verse-local alignment…";
  try{
   const records=await prepare();if(serial!==request)return;
   const lemma=norm($("gr-lemma").value.trim()),filters=fields.map(f=>[f,$("gr-"+f).value]).filter(x=>x[1]);
   const allowed=$("gr-confidence").value;
   const gotFilters=Object.entries(gotFields).map(([k,f])=>[f,$("gr-"+k).value]).filter(x=>x[1]);
   const url=new URL(location.href);url.searchParams.set('mode','reverse');
   for(const k of keys){const v=$('gr-'+k).value.trim();if(v)url.searchParams.set('gr-'+k,v);else url.searchParams.delete('gr-'+k);}
   history.replaceState(null,'',url);
   if(!lemma&&!filters.length&&!gotFilters.length){$("reverse-status").textContent="Specify a Greek or Gothic lexical or grammatical constraint.";rows=[];$("reverse-results").replaceChildren();$("reverse-summary").replaceChildren();$("reverse-more").hidden=true;return;}
   rows=records.filter(r=>(!lemma||norm(r.w.lemma)===lemma)&&filters.every(([f,v])=>r.w["morph_"+f]===v)).map(r=>({...r,links:r.links.filter(l=>(allowed==="all"||l.status===allowed)&&gotFilters.every(([f,v])=>l.t[f]===v))}));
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
   matrix(summary);
   shown=0;$("reverse-results").replaceChildren();render();$('reverse-export').disabled=!rows.length;
  }catch(e){if(serial===request)$("reverse-status").textContent="Reverse search unavailable: "+e.message;}
 }
 $("reverse-form").addEventListener("submit",e=>{e.preventDefault();search();});
 $("reverse-load").onclick=()=>prepare().then(()=>{$("reverse-load").hidden=true;$("reverse-status").textContent="Greek filters ready.";}).catch(e=>{$("reverse-status").textContent=e.message;});
 function matrix(panel){
  const g=$("gr-graxis").value,h=$("gr-gaxis").value;
  const cells=new Map(),xs=new Set(),ys=new Set(),denominators=new Map(),rowPairs=new Map();
  for(const r of rows){
   const x=r.w["morph_"+g]||"Unspecified";xs.add(x);denominators.set(x,(denominators.get(x)||0)+1);rowPairs.set(x,(rowPairs.get(x)||0)+r.links.length);
   for(const l of r.links){const y=l.t[gotFields[h]]||"Unspecified";ys.add(y);const k=JSON.stringify([x,y]);cells.set(k,(cells.get(k)||0)+1);}
  }
  const cols=[...ys].sort(),wrap=element("div","",panel);wrap.style.overflowX="auto";
  const table=element("table","",wrap);element("caption","Candidate-pair contingency table: Greek "+g+" × Gothic "+gotFields[h],table);
  const head=element("tr","",element("thead","",table));element("th","Greek / Gothic",head).scope="col";
  for(const y of cols)element("th",y,head).scope="col";
  element("th","Pairs",head).scope="col";
  element("th","Greek tokens",head).scope="col";
  const body=element("tbody","",table);
  for(const x of [...xs].sort()){
   const row=element("tr","",body);element("th",x,row).scope="row";let total=0;
   for(const y of cols){
    const n=cells.get(JSON.stringify([x,y]))||0;total+=n;
    const td=element("td","",row);
    const subset=rows.filter(r=>(r.w["morph_"+g]||"Unspecified")===x).map(r=>({...r,links:r.links.filter(l=>(l.t[gotFields[h]]||"Unspecified")===y)})).filter(r=>r.links.length);
    const label=n+" ("+(rowPairs.get(x)?(100*n/rowPairs.get(x)).toFixed(1):"0.0")+"%)";
    if(n){const b=element("button",label,td);b.type="button";b.title=subset.length+" distinct Greek tokens";b.onclick=()=>{viewRows=subset;shown=0;$("reverse-results").replaceChildren();$("reverse-drill").textContent=x+" × "+y+": "+subset.length+" Greek tokens, "+n+" pairs";$("reverse-clear-drill").hidden=false;render();};}
    else td.textContent="0";
   }
   element("td",String(total),row);element("td",String(denominators.get(x)),row);
  }
  element("p","Percentages are shares of eligible candidate pairs within each Greek row, not shares of Greek tokens. Greek token denominators include unmatched tokens. Select a nonzero cell to inspect its examples. TSV exports the complete query, not just the selected cell.",panel);
 }
 function exportRows(){
 const columns=["reference","greek_ordinal","greek_form","greek_lemma",...fields.map(f=>"greek_"+f),"gothic_ud_slot","gothic_proiel_id","tischendorf_proiel_id","gothic_sentence","gothic_form","gothic_lemma","gothic_pos","gothic_tense","gothic_mood","gothic_verbform","candidate_status"];
 const cell=x=>String(x??"").replace(/[\t\r\n]/g," ");
 const lines=[columns.join("\t")];
 for(const r of rows)for(const l of r.links.length?r.links:[null]){
 const t=l?.t;
 lines.push([r.ref,r.ordinal,r.w.word,r.w.lemma,...fields.map(f=>r.w["morph_"+f]),t?.id,l?.gothic_id,l?.greek_id,l?.s.id,t?.word,t?.lemma,t?.upos,t?.morph_Tense,t?.morph_Mood,t?.morph_VerbForm,l?.status??"no_eligible_candidate"].map(cell).join("\t"));
 }
 const blob=new Blob([lines.join("\n")+"\n"],{type:"text/tab-separated-values;charset=utf-8"});
 const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="greek-gothic-concordance.tsv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 $("reverse-export").onclick=exportRows;
 $("reverse-more").onclick=render;
 $("reverse-clear-drill").onclick=()=>{viewRows=null;shown=0;$("reverse-results").replaceChildren();$("reverse-drill").textContent="";$("reverse-clear-drill").hidden=true;render();};
 async function restore(){
 const p=new URLSearchParams(location.search);
 if(p.get("mode")!=="reverse"||!keys.some(k=>!["confidence","gaxis","graxis"].includes(k)&&p.has("gr-"+k)))return;
 try{await prepare();for(const k of keys)if(p.has("gr-"+k))$("gr-"+k).value=p.get("gr-"+k);$("reverse-load").hidden=true;await search();}
 catch(e){$("reverse-status").textContent=e.message;}
 }
 return {search,restore};
})();
