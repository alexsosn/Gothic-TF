"use strict";
const $ = id => document.getElementById(id);
let corpus = [], matches = [], offset = 0, selectedLexeme = null;
const lexemes = new Map();
let bookManifest=null, loadedScope=null, fullCorpusPromise=null, searchGeneration=0;
const bookPromises=new Map();
async function fetchJSON(url){
 const r=await fetch(url);if(!r.ok)throw Error(url+" HTTP "+r.status);return r.json();
}
function installCorpus(rows,scope){
 if(loadedScope===scope)return;
 corpus=rows;loadedScope=scope;allVerseGroups=null;lexemes.clear();
 for(const sentence of rows)for(const t of sentence.tokens)if(t.lemma){
  const key=lexKey(t);if(!lexemes.has(key))lexemes.set(key,[]);lexemes.get(key).push(t);
 }
}
async function ensureFullCorpus(){
 if(loadedScope==="all")return corpus;
 if(!fullCorpusPromise)fullCorpusPromise=fetchJSON("corpus.json").catch(e=>{fullCorpusPromise=null;throw e;});
 const rows=await fullCorpusPromise;installCorpus(rows,"all");return corpus;
}
async function ensureCorpus(book){
 if(loadedScope==="all"||loadedScope===book&&book)return corpus;
 if(!book||!bookManifest?.[book])return ensureFullCorpus();
 if(!bookPromises.has(book))bookPromises.set(book,fetchJSON("corpus-books/"+encodeURIComponent(book)+".json").catch(e=>{bookPromises.delete(book);throw e;}));
 const rows=await bookPromises.get(book);
 if(loadedScope==="all")return corpus;
 return rows;
}
const pageSize = 50;
let mode = 'reader';
const greekBooks={MATT:"Matthew",MARK:"Mark",LUKE:"Luke",JOHN:"John",ROM:"Romans","1COR":"1_Corinthians","2COR":"2_Corinthians",GAL:"Galatians",EPH:"Ephesians",PHIL:"Philippians",COL:"Colossians","1THESS":"1_Thessalonians","2THESS":"2_Thessalonians","1TIM":"1_Timothy","2TIM":"2_Timothy",TIT:"Titus",PHLM:"Philemon"};
let greekPromise=null,alignmentPromise=null,selectedToken=null;
const alignmentBooks=new Map(),morphBooks=new Map();
function cachedBook(cache,book,url,transform=x=>x){
 if(!cache.has(book))cache.set(book,fetchJSON(url).then(transform).catch(e=>{cache.delete(book);throw e;}));return cache.get(book);
}
function alignmentData(book){
 if(book&&bookManifest?.[book]&&!alignmentPromise)return cachedBook(alignmentBooks,book,"alignment-books/"+encodeURIComponent(book)+".json");
 if(!alignmentPromise)alignmentPromise=fetch("proiel-alignment.json").then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json()}).catch(e=>{alignmentPromise=null;throw e;});
 return alignmentPromise;
}
let morphPromise=null;
function morphData(book){
 if(book&&!morphPromise)return cachedBook(morphBooks,book,"greek-books/"+encodeURIComponent(book)+".json",rows=>new Map(rows.map(v=>[[v.book,v.chapter,v.verse].join(":"),v.words])));
 if(!morphPromise)morphPromise=fetch("https://alexsosn.github.io/sblgnt/data/morphgnt.json").then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json()}).then(rows=>new Map(rows.map(v=>[ [v.book,v.chapter,v.verse].join(":"),v.words]))).catch(e=>{morphPromise=null;throw e;});
 return morphPromise;
}
async function showEdition(panel,link,context,t){
 const section=element("section","",panel);
 element("h3","MorphGNT SBLGNT candidates",section);
 try{
 const words=(await morphData(link.ref[0])).get(link.ref.join(":"));
 if(selectedToken!==t.id)return;
 if(!words){element("p","No corresponding MorphGNT verse.",section);return;}
 const index=context.findIndex(x=>x.id===link.greek_id);
 const pairs=EditionAlignment.align(context,words).filter(x=>x.i===index);
 const status=new Map(pairs.map(x=>[x.j,x.status]));
 const line=element("p","",section);line.lang="grc";
 words.forEach((w,j)=>{
 const s=status.get(j);
 const n=element(s?"mark":"span",w.text??w.word,line);
 if(s){n.className="alignment-"+s;n.title=s.replaceAll("_"," ")+" · "+(w.lemma||"");}
 line.append(document.createTextNode(" "));
 });
 const labels={mandatory_lcs:"Mandatory exact-form LCS",ambiguous_lcs:"Ambiguous exact-form LCS",unique_lemma_gap:"Unique lemma in gap"};
 for(const p of pairs)element("p",words[p.j].word+" — "+labels[p.status],section);
 if(!pairs.length)element("p","No conservative candidate in this edition.",section);
 }catch(e){if(selectedToken===t.id)element("p","MorphGNT unavailable: "+e.message,section);}
}
function showAlignment(t){
 selectedToken=t.id;
 const panel=$("alignment-detail");
 panel.replaceChildren();
 element("p","Loading PROIEL word correspondence…",panel);
 alignmentData(ref(t)[0]).then(data=>{
 if(selectedToken!==t.id)return;
 panel.replaceChildren();
 const link=data.links[String(t.id)];
 if(!link){element("p","No original PROIEL word alignment for this token.",panel);return;}
 const word=element("strong",link.form,panel);word.lang="grc";
 element("p","Lemma: "+(link.lemma||"—"),panel);
 const context=data.verses?.[link.ref.join(":")]||[];
 const line=element("p","",panel);line.lang="grc";
 for(const token of context){
  const n=element(token.id===link.greek_id?"mark":"span",token.form,line);
  n.title=token.lemma||"";
  line.append(document.createTextNode(" "));
 }

 element("p","Tischendorf 1869 · original PROIEL link "+link.gothic_id+" → "+link.greek_id,panel);
 if(link.split)element("p","Multiple UD slots share this original token.",panel);
 const [book,ch,v]=link.ref;
 const a=element("a","Open corresponding SBLGNT verse",panel);
 a.href="https://alexsosn.github.io/sblgnt/?"+new URLSearchParams({book,chapter:ch,verse:v})+"#v-"+v;
 showEdition(panel,link,context,t);
 }).catch(e=>{if(selectedToken===t.id)panel.textContent="Alignment unavailable: "+e.message;});
}

function greekData(){
 if(!greekPromise)greekPromise=fetch("https://alexsosn.github.io/sblgnt/data/verses.json").then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json()}).then(rows=>new Map(rows.map(v=>[v.book+":"+v.chapter+":"+v.verse,v.text]))).catch(e=>{greekPromise=null;throw e;});
 return greekPromise;
}
function parallel(article,s){
 const panel=element("section","",article);panel.className="parallel-text";panel.lang="grc";
 const refs=unique(s.tokens.map(t=>t.ref));
 greekData().then(data=>{
 for(const value of refs){
  const [book,ch,v]=ref({ref:value});
  const name=greekBooks[book];
  if(!name||!/^\d+$/.test(ch)||!/^\d+$/.test(v)){element("p","No canonical verse correspondence: "+value,panel);continue;}
  const key=name+":"+Number(ch)+":"+Number(v);
  const a=element("a",name.replaceAll("_"," ")+" "+ch+":"+v,panel);
  a.href="https://alexsosn.github.io/sblgnt/?"+new URLSearchParams({book:name,chapter:ch,verse:v})+"#v-"+v;
  element("p",data.get(key)??"No corresponding verse in Faithlife SBLGNT",panel);
 }
 }).catch(e=>{panel.textContent="Greek layer unavailable: "+e.message;});
}

const workspaceGroup={reader:"read",parallel:"read",lexicon:"search",lab:"search",dictionary:"dictionary",reverse:"research"};
const workspaceStates=new Map();
const corpusRouteFields=["book","chapter","verse","query","query-field","query-match","search-context","pos","feature","value"];
function rememberWorkspace(){
 const group=workspaceGroup[mode];
 const p=new URLSearchParams(location.search);
 const state={mode,scroll:window.scrollY,route:p.toString()};
 if(group==="read"||group==="search"){
  state.fields=Object.fromEntries(corpusRouteFields.map(id=>[id,$(id).value]));
  state.gothic=$("gothic").checked;state.lexeme=selectedLexeme;
  state.slot=selectedToken;state.offset=offset;state.inspector=$("inspector").classList.contains("is-open");
 }
 workspaceStates.set(group,state);
}
async function switchWorkspace(group){
 if(group===workspaceGroup[mode])return;
 rememberWorkspace();
 const state=workspaceStates.get(group);
 const next=state?.mode||{read:"reader",search:"lexicon",dictionary:"dictionary",research:"reverse"}[group];
 setMode(next,false);
 if(state?.fields){
  $("book").value=state.fields.book;chapters();
  for(const id of corpusRouteFields)$(id).value=state.fields[id];
  $("gothic").checked=state.gothic;selectedLexeme=state.lexeme;
 }
 selectedToken=null;
 closeInspector(false);
 if(group==="dictionary"||group==="research"){
  GothicRouter.write("?"+(state?.route||new URLSearchParams({mode:next})));
  if(group==="dictionary")await WulfilaDictionary.restore();
  else await ReverseSearch.restore();
 }else {
  await search();
  if(workspaceGroup[mode]!==group)return;
  while(state?.offset>offset&&!$("more").hidden)render();
  if(state?.slot!=null&&state.inspector){const token=$("results").querySelector(`[data-slot="${CSS.escape(String(state.slot))}"]`);if(token)token.click();}
 }
 if(state&&workspaceGroup[mode]===group)window.scrollTo(0,state.scroll);
}
function setMode(next, refresh=true) {
  ++searchGeneration;
  mode = ['reader','lexicon','lab','parallel','reverse','dictionary'].includes(next) ? next : 'reader';
  const group=workspaceGroup[mode];
  document.body.dataset.workspace=group;
  $("chapter-navigation").hidden=group!=="read";
  $("corpus-submit").textContent=group==="read"?"Go to passage":"Search";
  updateChapterNavigation();
  document.querySelectorAll('[data-workspace]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.workspace===group)));
  document.querySelectorAll('[data-mode]').forEach(b=>{b.hidden=b.dataset.group!==group;b.setAttribute('aria-pressed',String(b.dataset.mode===mode));});
  $("modes").hidden=group==="dictionary"||group==="research";
  document.querySelectorAll('[data-lab]').forEach(e=>e.hidden=mode!=='lab');
  document.querySelectorAll('[data-search]').forEach(e=>e.hidden=mode==='reader'||mode==='parallel');
  $('mode-help').textContent={reader:'Select a passage and inspect its words.',lexicon:'Find a lemma or word form and open its concordance.',lab:'Combine reference, lexical and grammatical filters.',parallel:'Read verse-aligned Gothic and MorphGNT Greek. Select a word in either language to highlight its candidates.',reverse:'Search Greek morphology and examine Gothic candidate correspondences.',dictionary:'Browse Project Wulfila lexemes and Streitberg dictionary entries.'}[mode];
  if(mode==='reader'||mode==='parallel') { $('query').value=''; selectedLexeme=null; }
  if(mode!=='lab') for(const id of ['pos','feature','value']) $(id).value='';
  $('reverse-panel').hidden=mode!=='reverse';
  $('dict-panel').hidden=mode!=='dictionary';
  $('filters').hidden=mode==='reverse'||mode==='dictionary';
  $('results').hidden=mode==='reverse'||mode==='dictionary';
  $('lexemeSummary').hidden=mode==='reverse'||mode==='dictionary';
  if(mode==='dictionary'){$('more').hidden=true;$('status').textContent='Local dictionary workspace';if(refresh){GothicRouter.write('?mode=dictionary');WulfilaDictionary.search();}}
  else if(mode==='reverse'){$('more').hidden=true;$('status').textContent='Greek to Gothic research workspace';if(refresh)GothicRouter.write('?mode=reverse');}
  else if(refresh) search();
}

function options(id, values) {
  const el = $(id);
  const old = el.value;
  el.replaceChildren(new Option(id === "feature" ? "None" : "All", ""));
  for (const v of values) el.add(new Option(v,v));
  el.value = values.includes(old)?old:"";
}
const unique = xs => [...new Set(xs)];
function ref(t) {
  const m = /^(.*?)_(.*?)\.(.*)$/.exec(t.ref || "");
  return m ? m.slice(1) : ["","",""];
}
function chapterSequence(){
 return Object.entries(bookManifest||{}).flatMap(([book,info])=>(info.chapters||[]).map(chapter=>({book,chapter:String(chapter)})));
}
function updateChapterNavigation(){
 const sequence=chapterSequence(),i=sequence.findIndex(x=>x.book===$("book").value&&x.chapter===$("chapter").value);
 $("previous-chapter").disabled=i<=0;
 $("next-chapter").disabled=i<0||i>=sequence.length-1;
}
function stepChapter(delta){
 const sequence=chapterSequence(),i=sequence.findIndex(x=>x.book===$("book").value&&x.chapter===$("chapter").value);
 const next=i<0?null:sequence[i+delta];if(!next)return;
 $("book").value=next.book;chapters();$("chapter").value=next.chapter;$("verse").value="";
 closeInspector(false);selectedToken=null;updateChapterNavigation();search();
}
$("previous-chapter").onclick=()=>stepChapter(-1);
$("next-chapter").onclick=()=>stepChapter(1);
$("chapter").addEventListener("change",updateChapterNavigation);
function chapters() {
 const selected=$("book").value;
 const values=selected?bookManifest?.[selected]?.chapters||[]:unique(Object.values(bookManifest||{}).flatMap(x=>x.chapters));
 options("chapter",values);
 if(selected&&!$("chapter").value&&(mode==="reader"||mode==="parallel"))$("chapter").value=values.find(v=>/^\d+$/.test(v))||values[0]||"";
 updateChapterNavigation();
}
function element(tag, value, parent) {
  const node=document.createElement(tag);node.textContent=value;parent.append(node);return node;
}
const gothicAlphabet="abgdeqzþiklmnj uprst wfxƕo".replaceAll(" ","");
const gothicLetters=Array.from("𐌰𐌱𐌲𐌳𐌴𐌵𐌶𐌸𐌹𐌺𐌻𐌼𐌽𐌾𐌿𐍀𐍂𐍃𐍄𐍅𐍆𐍇𐍈𐍉");
function gothicForm(value){return Array.from(String(value??"")).map(c=>gothicLetters[gothicAlphabet.indexOf(c.toLowerCase())]||c).join("");}
function bothScripts(latin,unicode){const a=String(latin??""),b=unicode||gothicForm(a);return a===b?a:b+" · "+a;}
function script(t) { return $("gothic").checked ? t.g_word_utf8 : t.word; }
function lexKey(t) { return JSON.stringify([t.lemma,t.upos]); }
function showLexeme(t) {
  if(workspaceGroup[mode]!=="search")rememberWorkspace();
  setMode('lexicon',false);
  selectedLexeme=lexKey(t);
  $("book").value="";chapters();
  $("chapter").value="";$("verse").value="";$("query").value="";
  $("pos").value="";$("feature").value="";$("value").value="";
  search();
}
function tree(s,t) {
  const panel=$("tree");panel.replaceChildren();
  const byHead=new Map();
  for(const word of s.tokens) {
    const key=word.heads[0]??0;
    if(!byHead.has(key))byHead.set(key,[]);
    byHead.get(key).push(word);
  }
  function branch(word, parent, ancestors) {
    const li=document.createElement("li");parent.append(li);
    const button=element("button",script(word)+" · "+word.deprel,li);
    button.type="button";button.className="treeword";
    if(word.id===t.id)button.classList.add("hit");
    button.addEventListener("click",()=>inspect(word,s));
    if(ancestors.has(word.id))return;
    const children=byHead.get(word.id)||[];
    if(children.length) {
      const ul=document.createElement("ul");li.append(ul);
      for(const child of children)branch(child,ul,new Set([...ancestors,word.id]));
    }
  }
  const ul=document.createElement("ul");panel.append(ul);
  for(const root of byHead.get(0)||[])branch(root,ul,new Set());
}
let manuscriptPromise=null;
let lexicalPromise=null;
function showWulfilaLexical(t,id){
 const panel=$("wulfila-lexical");panel.replaceChildren();
 Promise.all([WulfilaSource.lexical(),WulfilaSource.evidence(ref(t)[0]),alignmentData(ref(t)[0])]).catch(()=>null).then(data=>{
 if(selectedToken!==t.id)return;
 if(!data){panel.textContent="Lexical data unavailable.";return;}
 const [lexical,evidence,alignment]=data;
 const link=alignment.wulfila?.[String(t.id)],record=evidence[id]?.analysis;
 if(!record||!link||link.word!==id||record.segment!==link.segment||record.witness!==link.witness)return;
 function sourceText(n){return (n.text||"")+n.children.map(c=>sourceText(c)+(c.tail||"")).join("");}
 for(const [i,g] of record.groups.entries()){
  const group=element("section","",panel);
  element("h3","Analysis "+(i+1)+" · verified: "+(g.verified??"unspecified"),group);
  for(const l of g.options){
   const lex=lexical.lexemes[l.ref];
   const block=element("details","",group);
   element("summary",(l.ref||"Unresolved lemma")+" · "+l.tags.flatMap(t=>{const labels=lexical.names.get("tag:"+t)||[];return labels.length?labels:[t];}).join(", "),block);
   if(l.subtoken!==null)element("p","Subtoken: "+l.subtoken,block);
   if(!lex){element("p","Unresolved source reference",block);continue;}
   element("p",lex.pos.join(", "),block);
   element("p",sourceText(lex.record),block);
   for(const d of lex.dictionary)element("p",sourceText(d),block);
  }
 
 }

 for(const s of record.subtokens)element("p","Subtokens: "+sourceText(s),panel);
 });
}
function showManuscript(t){
 $("wulfila-lexical").replaceChildren();
 const panel=$("manuscript-detail");panel.replaceChildren();
 Promise.all([alignmentData(ref(t)[0]),WulfilaSource.evidence(ref(t)[0])]).catch(()=>null).then(data=>{
 if(selectedToken!==t.id)return;
 if(!data){element("p","Wulfila source evidence unavailable.",panel);return;}
 const [a,evidence]=data;
 const l=a.wulfila?.[String(t.id)],record=l&&evidence[l.word],token=record?.analysis;
 const item=token&&token.segment===l.segment&&token.witness===l.witness?{...l,form:token.form,match:token.form===l.form?"exact form":"different source form",pages:record.pages,apparatus:record.apparatus}:null;
 if(!item)return;
 element("p",item.word+" · "+item.form+" · "+item.match,panel);
 if($("wulfila-lexical").closest("details").open)showWulfilaLexical(t,item.word);
 for(const p of item.pages){
 const row=element("p",p.witness+" · "+p.label+" (derived page membership)",panel);
 for(const url of p.facsimiles){const a=element("a"," View facsimile",row);a.href=url;a.target="_blank";a.rel="noopener noreferrer";}
 }

 for(const app of item.apparatus){
 element("h3","Apparatus "+(app.id||""),panel);
 for(const r of app.readings){const p=element("p",r.witnesses.join(", ")+" · "+(r.words.map(w=>w.form||w.id).join(" ")||"[no word tokens]"),panel);p.title=r.words.map(w=>w.id).join(", ");}
 }
 });
}
let inspectorTrigger=null;
function openInspector(form,lemma,features){
 const panel=$("word-overview");panel.replaceChildren();
 element("strong",form,panel);element("p",lemma||"No lemma",panel);
 element("small",features.filter(Boolean).join(" · "),panel);
 inspectorTrigger=document.activeElement;
 $("inspector").classList.add("is-open");document.body.classList.add("inspector-open");
}
function setInspectorExpanded(expanded){
 $("inspector").classList.toggle("is-expanded",expanded);
 document.body.classList.toggle("inspector-expanded",expanded);
 $("inspector-expand").setAttribute("aria-expanded",String(expanded));
 $("inspector-expand").textContent=expanded?"Compact view":"Full analysis";
}
function closeInspector(restoreFocus=true){
 $("inspector").classList.remove("is-open");document.body.classList.remove("inspector-open");
 setInspectorExpanded(false);
 if(restoreFocus&&inspectorTrigger?.isConnected)inspectorTrigger.focus({preventScroll:true});
}
$("inspector-expand").onclick=()=>setInspectorExpanded(!$("inspector").classList.contains("is-expanded"));
$("inspector-close").onclick=()=>closeInspector();
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&$("inspector").classList.contains("is-open"))$("inspector-close").click();});
function inspect(t,s) {
  openInspector(bothScripts(t.word,t.g_word_utf8),bothScripts(t.lemma,t.lex_utf8),[t.upos,...Object.entries(t).filter(([k])=>k.startsWith("morph_")).map(([k,v])=>k.slice(6)+": "+v)]);
  const head = s.tokens.find(x=>t.heads.includes(x.id));
  const dependents = s.tokens.filter(x=>x.heads.includes(t.id));
  const fields = Object.entries(t).filter(([k])=>k!=="heads").map(([k,v])=>k+": "+v);
  fields.push("Head: "+(head?head.word+" ("+t.deprel+")":"ROOT"));
  fields.push("Dependents: "+dependents.map(x=>x.word+" ("+x.deprel+")").join(", "));
  $("detail").textContent=fields.join("\n");
  $("lexemeLink").hidden=!t.lemma;
  $("lexemeLink").onclick=()=>showLexeme(t);
  $("lexemeLink").textContent="Lexeme: "+bothScripts(t.lemma,t.lex_utf8)+" · "+(t.upos||"")+" ("+(t.freq_lex||0)+" occurrences)";
  tree(s,t);
  showAlignment(t);
  const english=element("section","",$("word-overview"));
  GothicEnglish.load().then(async entries=>{let c=GothicEnglish.candidates(entries,t.lemma,t.upos,t.word);if(selectedToken!==t.id)return;GothicEnglish.render(english,c.rows,c.matched);try{c=await GothicEnglish.tokenCandidates(entries,t);}catch(e){console.warn("Wulfila lexical bridge unavailable",e);return;}if(selectedToken===t.id){english.replaceChildren();GothicEnglish.render(english,c.rows,c.matched);}}).catch(e=>{if(selectedToken===t.id)english.textContent="English glossary unavailable: "+e.message;});
  const manuscript=$("manuscript-detail"), lexical=$("wulfila-lexical");
  manuscript.textContent="Open this section to load manuscript evidence.";lexical.textContent="Open this section to load Wulfila analyses.";
  manuscript.closest("details").ontoggle=()=>{if(manuscript.closest("details").open&&selectedToken===t.id)showManuscript(t);};
  lexical.closest("details").ontoggle=()=>{if(lexical.closest("details").open&&selectedToken===t.id)alignmentData(ref(t)[0]).then(a=>{const l=a.wulfila?.[String(t.id)];if(selectedToken===t.id&&l)showWulfilaLexical(t,l.word);});};
  if(manuscript.closest("details").open)showManuscript(t);
  else if(lexical.closest("details").open)alignmentData(ref(t)[0]).then(a=>{const l=a.wulfila?.[String(t.id)];if(selectedToken===t.id&&l)showWulfilaLexical(t,l.word);});
}
let matchingSlots=new Set(),allVerseGroups=null;
function predicate(t){return matchingSlots.has(t.id);}
function compileQuery(){
 const norm=x=>String(x??"").normalize("NFC").toLowerCase();
 const book=$("book").value,chapter=$("chapter").value,verse=$("verse").value.trim();
 const q=norm($("query").value.trim()),word=$("query-field").value==="word",contains=$("query-match").value==="contains";
 const pos=$("pos").value,field=$("feature").value,value=$("value").value.trim(),lex=selectedLexeme;
 return t=>{
  const [b,c,v]=ref(t);
  if((book&&b!==book)||(chapter&&c!==chapter)||(verse&&v!==verse)||(pos&&t.upos!==pos)||(field&&String(t[field]??"")!==value)||(lex&&lexKey(t)!==lex))return false;
  return !q||(word?[t.word,t.g_word_utf8]:[t.lemma,t.lex_utf8]).some(x=>contains?norm(x).includes(q):norm(x)===q);
 };
}
let resultGroups=[];
function verseResults(){return mode==="parallel"||(["lexicon","lab"].includes(mode)&&$("search-context").value!=="sentence");}
function render() {
  if(verseResults()){
    const groups=resultGroups;
    for(const g of groups.slice(offset,offset+20))ParallelReader.render($("results"),g,{greek:mode==="parallel"||$("search-context").value==="parallel",hits:mode!=="parallel"?new Set(g.items.filter(({t})=>predicate(t)).map(({t})=>t.id)):null});
    offset+=20;$("more").hidden=offset>=groups.length;return;
  }
  for (const s of matches.slice(offset,offset+pageSize)) {
    const article=document.createElement("article");
    const label=document.createElement("small");
    label.textContent=unique(s.tokens.map(t=>t.ref)).join(" · ")+" — "+s.id;
    article.append(label,document.createElement("br"));
    for (const t of s.tokens) {
      const button=document.createElement("button");
      button.type="button";button.className="token";button.dataset.slot=t.id;
      if (predicate(t)&&(selectedLexeme||$("query").value||$("pos").value||$("feature").value)) button.classList.add("hit");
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
async function search({replace=false}={}) {
 const generation=++searchGeneration,book=$("book").value;
 try{
  if(loadedScope!=="all"&&loadedScope!==book){$("status").textContent="Loading "+(book||"full corpus")+"…";$("more").hidden=true;}
  const rows=await ensureCorpus(book);
  if(generation!==searchGeneration)return;
  if(loadedScope!=="all"&&rows!==corpus)installCorpus(rows,book);
  ParallelReader.clear();
  const test=compileQuery();matchingSlots=new Set();matches=[];
  for(const s of corpus){let found=false;for(const t of s.tokens)if(test(t)){matchingSlots.add(t.id);found=true;}if(found)matches.push(s);}
  if(verseResults()&&!allVerseGroups)allVerseGroups=ParallelReader.groups(corpus);
  resultGroups=verseResults()?allVerseGroups.filter(g=>g.items.some(({t})=>predicate(t))):[];
  offset=0;$("results").replaceChildren();
  const count=matchingSlots.size;
  $("status").textContent=mode==="parallel"?resultGroups.length+" verse pairs":count+" matching tokens in "+(verseResults()?resultGroups.length+" verses":matches.length+" sentences");
  const summary=$("lexemeSummary");summary.replaceChildren();
  if(selectedLexeme) {
    const [lemma,pos]=JSON.parse(selectedLexeme);
    element("h2",bothScripts(lemma)+" · "+pos,summary);
    const english=element("section","",summary);
    GothicEnglish.load().then(entries=>{if(english.isConnected){const c=GothicEnglish.candidates(entries,lemma,pos);GothicEnglish.render(english,c.rows,c.matched);}}).catch(e=>{english.textContent="English glossary unavailable: "+e.message;});
    const entries=lexemes.get(selectedLexeme)||[];
    element("p",entries.length+" corpus occurrences",summary);
    const forms=new Map();
    for(const t of entries)forms.set(t.word,(forms.get(t.word)||0)+1);
    element("p","Forms: "+[...forms.entries()].sort((a,b)=>b[1]-a[1]).map(([f,n])=>bothScripts(f)+" ("+n+")").join(", "),summary);
    const clear=element("button","Clear lexeme filter",summary);
    clear.type="button";clear.onclick=()=>{selectedLexeme=null;search();};
  }
  const p=new URLSearchParams();
  for(const id of ["book","chapter","verse","query","query-field","query-match","search-context","pos","feature","value"])if($(id).value)p.set(id,$(id).value);
  if(!$("gothic").checked)p.set("script","latin");
  if(selectedLexeme)p.set("lexeme",selectedLexeme);
  if(mode!=='reader')p.set('mode',mode);
  const slot=new URLSearchParams(location.search).get("slot");
  if(mode==="parallel"&&slot&&matches.some(s=>s.tokens.some(t=>String(t.id)===slot&&predicate(t))))p.set("slot",slot);
  GothicRouter.write(location.pathname+(p.size?"?"+p:""),{replace});
  updateChapterNavigation();
  render();
 }catch(e){if(generation===searchGeneration)$("status").textContent="Unable to load corpus: "+e.message;}
}
document.querySelectorAll("[data-mode]").forEach(b=>b.addEventListener("click",()=>setMode(b.dataset.mode)));
document.querySelectorAll("[data-workspace]").forEach(b=>b.addEventListener("click",()=>switchWorkspace(b.dataset.workspace).catch(e=>{$("status").textContent=e.message;})));
$("filters").addEventListener("submit",e=>{e.preventDefault();selectedLexeme=null;search();});
$("book").addEventListener("change",chapters);
$("more").addEventListener("click",render);
$("gothic").addEventListener("change",search);
fetchJSON("corpus-books.json").then(async manifest=>{
 bookManifest=manifest;
 options("book",Object.keys(manifest));
 const p=new URLSearchParams(location.search);
 const initial=p.get("mode")||(p.has("feature")||p.has("pos")?"lab":p.has("lexeme")||p.has("query")?"lexicon":"reader");
 setMode(initial,false);
 $("book").value=p.get("book")||((mode==="reader"||mode==="parallel")?Object.keys(manifest)[0]:"");chapters();
 options("pos",unique(Object.values(manifest).flatMap(x=>x.pos||[])).sort());
 options("feature",unique(Object.values(manifest).flatMap(x=>x.features||[])).sort());
 for(const id of ["chapter","verse","query","pos","feature","value"])if(id!=="chapter"||p.has(id))$(id).value=p.get(id)||"";
 if(p.has("lexeme")){try{const key=JSON.parse(p.get("lexeme"));if(Array.isArray(key)&&key.length===2)selectedLexeme=p.get("lexeme");}catch{}}
 $("search-context").value=["verse","parallel","sentence"].includes(p.get("search-context"))?p.get("search-context"):"verse";
 $("query-field").value=p.get("query-field")==="word"?"word":"lemma";
 $("query-match").value=p.get("query-match")==="contains"?"contains":"exact";
 $("gothic").checked=p.get("script")!=="latin";
 if(mode==="dictionary")await WulfilaDictionary.restore();
 else if(mode==="reverse")ReverseSearch.restore();
 else{
  await search({replace:true});
  const slot=p.get("slot");
  if(slot&&mode==="parallel"){
   const b=document.querySelector(`.gothic-token[data-slot="${CSS.escape(slot)}"]`);
   if(b){b.scrollIntoView({block:"center"});b.click();}
  }
 }
}).catch(e=>{$("status").textContent="Unable to load corpus: "+e.message;});
