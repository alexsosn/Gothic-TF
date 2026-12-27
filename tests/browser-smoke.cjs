const {chromium,firefox}=require("playwright");
const engine=process.env.BROWSER==="firefox"?firefox:chromium;
const assert=require("node:assert/strict");
const fs=require("node:fs/promises");
(async()=>{
 const browser=await engine.launch({headless:true});
 try{
 const page=await browser.newPage({acceptDownloads:true,viewport:{width:1440,height:1000}});
 await fs.mkdir("ux-screenshots",{recursive:true});
 async function capture(name){await page.screenshot({path:"ux-screenshots/"+(process.env.BROWSER||"chromium")+"-"+name+".png",animations:"disabled"});}
 async function noOverflow(){assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),"page horizontal overflow");}
 const errors=[];
 page.on("pageerror",e=>errors.push(e.message));
 // Use the independently generated, pinned Greek fixture, not a mutable live deployment.
 await page.route("https://alexsosn.github.io/sblgnt/data/morphgnt.json",r=>r.fulfill({path:"/tmp/morphgnt-browser.json",contentType:"application/json"}));
 await page.goto("http://127.0.0.1:8765/?mode=reverse&gr-pos=verb&gr-tense=aorist&gr-mood=participle&gr-confidence=mandatory_lcs");
 await page.waitForFunction(()=>document.querySelector("#reverse-status").textContent.includes("candidate pairs."),{},{timeout:120000});
 const status=await page.locator("#reverse-status").innerText();
 const counts=status.match(/^(\d+) Greek tokens.*; (\d+) with eligible Gothic candidates; (\d+) candidate pairs/);
 assert.ok(counts&&Number(counts[2])>0,status);
 assert.equal(await page.locator("#gr-tense").inputValue(),"aorist");
 await page.locator("#reverse-summary table button").first().click();
 assert.ok((await page.locator("#reverse-drill").innerText()).includes("Greek tokens"));
 await page.locator("#reverse-results article button").first().click();
 await page.waitForFunction(()=>document.querySelector("#alignment-detail").textContent.includes("Tischendorf 1869"));
 await page.waitForFunction(()=>document.querySelector("#alignment-detail").textContent.includes("Mandatory exact-form LCS"));
 await page.locator("#reverse-clear-drill").click();
 assert.equal(await page.locator("#reverse-drill").innerText(),"");
 const pending=page.waitForEvent("download");
 await page.locator("#reverse-export").click();
 const download=await pending;
 const lines=(await fs.readFile(await download.path(),"utf8")).trimEnd().split("\n");
 const header=lines.shift().split("\t");
 assert.equal(header.length,24);
 assert.ok(lines.every(l=>l.split("\t").length===header.length));
 assert.equal(lines.length,Number(counts[1])-Number(counts[2])+Number(counts[3]));
 assert.ok(lines.every(l=>l.endsWith("mandatory_lcs")||l.endsWith("no_eligible_candidate")));
 await page.locator('[data-workspace="read"]').click();
 await page.locator("#book").selectOption("MARK");
 await page.locator("#chapter").selectOption("1");
 await page.locator("#filters button").click();
 assert.ok(await page.locator("#results .token").count());
 await page.locator("#results .token").first().click();
 assert.ok(await page.locator("#tree .treeword").count());
 await page.locator('[data-mode="parallel"]').click();
 await page.waitForFunction(()=>document.querySelector(".verse-pair .greek-token"));
 const cards=page.locator(".verse-pair");
 const headings=await cards.locator("h3").allTextContents();
 assert.equal(new Set(headings).size,headings.length,"one card per verse");
 let found=false;
 for(const card of await cards.all()){
  for(const token of await card.locator(".gothic-token").all()){
   await token.click();
   if(await card.locator(".greek-token.parallel-linked").count()){
    assert.equal(await card.locator(".gothic-token.parallel-selected").count(),1);
    await card.locator(".greek-token.parallel-linked").first().click();
    assert.ok(await card.locator(".gothic-token.parallel-linked").count());
    assert.equal(await card.locator(".greek-token.parallel-selected").count(),1);
    assert.ok((await page.locator("#word-overview").innerText()).includes("pos:"));
    assert.ok((await page.locator("#detail").textContent()).includes("pos:"));
    found=true;break;
   }
  }
  if(found)break;
 }
 assert.ok(found,"expected at least one bidirectional word alignment in Mark 1");
 await noOverflow();await capture("desktop-parallel-selected");
 await page.setViewportSize({width:390,height:844});
 await page.locator(".verse-pair .gothic-token").first().click();
 assert.ok(await page.locator("#inspector").isVisible());
 assert.ok(await page.locator("#word-overview strong").count());
 await noOverflow();await capture("mobile-inspector");
 await page.locator("#inspector-close").click();
 assert.equal(await page.locator("#inspector").isVisible(),false);
 await noOverflow();await capture("mobile-parallel");
 await page.locator('[data-workspace="search"]').click();
 assert.ok(await page.locator('[data-mode="lab"]').isVisible());
 assert.equal(await page.locator('[data-mode="parallel"]').isVisible(),false);
 await noOverflow();await capture("mobile-search");
 // Independently compute expected counts from the selected linguistic field.
 const example=await page.evaluate(()=>{const ts=corpus.flatMap(s=>s.tokens);const norm=x=>String(x??"").normalize("NFC").toLowerCase();const t=ts.find(t=>t.lemma&&t.word!==t.lemma&&ts.some(x=>x.word===t.lemma));const q=norm(t.lemma);return {query:t.lemma,unicode:t.lex_utf8,lemma:ts.filter(x=>norm(x.lemma)===q).length,word:ts.filter(x=>norm(x.word)===q).length};});
 await page.locator("#book").selectOption("");
 await page.locator("#chapter").selectOption("");
 await page.locator("#verse").fill("");
 await page.locator("#query").fill(example.query);
 await page.locator("#query-field").selectOption("lemma");
 await page.locator("#query-match").selectOption("exact");
 await page.locator("#filters button").click();
 assert.ok((await page.locator("#status").innerText()).startsWith(example.lemma+" matching tokens"));
 await page.locator("#query-field").selectOption("word");
 await page.locator("#filters button").click();
 assert.ok((await page.locator("#status").innerText()).startsWith(example.word+" matching tokens"));
 assert.equal(new URL(page.url()).searchParams.get("query-field"),"word");
 await page.locator("#query-field").selectOption("lemma");
 await page.locator("#query").fill(example.unicode);
 await page.locator("#filters button").click();
 assert.ok((await page.locator("#status").innerText()).startsWith(example.lemma+" matching tokens"));
 const expected=await page.evaluate(()=>[...matchingSlots].sort((a,b)=>a-b));
 assert.ok(await page.locator(".verse-pair .gothic-token.hit").count());
 assert.equal(await page.locator(".verse-pair .greek-token").count(),0);
 await page.locator("#search-context").selectOption("parallel");
 await page.locator("#filters button").click();
 await page.waitForFunction(()=>document.querySelector(".verse-pair .greek-token"));
 assert.deepEqual(await page.evaluate(()=>[...matchingSlots].sort((a,b)=>a-b)),expected);
 await noOverflow();await capture("mobile-bilingual-search");
 await page.locator("#search-context").selectOption("sentence");
 await page.locator("#filters button").click();
 assert.equal(await page.locator(".verse-pair").count(),0);
 assert.ok(await page.locator("#results .token.hit").count());
 assert.deepEqual(await page.evaluate(()=>[...matchingSlots].sort((a,b)=>a-b)),expected);
 await page.locator('[data-workspace="research"]').click();
 assert.ok(await page.locator("#reverse-panel").isVisible());
 await page.locator('[data-workspace="dictionary"]').click();
 await page.waitForFunction(()=>document.querySelector("#dict-status").textContent==="3655 lexemes",null,{timeout:120000});
 await page.locator("#dict-query").fill("waurd");
 await page.locator("#dict-field").selectOption("head");
 await page.locator("#dict-method").selectOption("exact");
 assert.equal(await page.locator('#dict-method option[value="ranked"]').evaluate(el=>el.disabled),true);
 await page.locator("#dict-form button").click();
 await page.waitForFunction(()=>document.querySelector("#dict-results article"));
 await page.locator("#dict-results article button").first().click();
 await page.waitForFunction(()=>document.querySelector("#dict-entry h4")?.textContent.includes("candidate")||document.querySelector("#dict-entry details"));
 assert.ok((await page.locator("#dict-entry").textContent()).includes("candidate token occurrences"));
 assert.ok(await page.locator("#dict-entry details").count());
 await page.waitForFunction(()=>document.querySelector(".dict-concordance a"));
 assert.ok(await page.locator(".dict-concordance mark").count());
 assert.ok(await page.locator(".dict-concordance article").count()<=20);
 await capture("mobile-dictionary");
 const passage=await page.locator(".dict-concordance a").first().getAttribute("href");
 await page.goto(new URL(passage,page.url()).href);
 await page.waitForFunction(()=>document.querySelector(".gothic-token.parallel-selected"));
 assert.equal(await page.locator(".gothic-token.parallel-selected").getAttribute("data-slot"),new URL(page.url()).searchParams.get("slot"));
 const evidence=await page.evaluate(async()=>{
  const e=await WulfilaSource.edition(),a=await alignmentData();
  const linked=Object.entries(a.wulfila).find(([slot,l])=>e.lookup(l.word)?.pages.some(p=>p.facsimiles.length));
  return {words:e.words.size,apps:e.apps.size,slot:linked?.[0]};
 });
 assert.equal(evidence.words,67404);assert.equal(evidence.apps,3801);assert.ok(evidence.slot);
 await page.evaluate(slot=>{for(const s of corpus){const t=s.tokens.find(t=>String(t.id)===slot);if(t){inspect(t,s);break;}}},evidence.slot);
 await page.locator("#manuscript-detail").evaluate(el=>{el.closest("details").open=true;});
 await page.waitForFunction(()=>document.querySelector("#manuscript-detail a"));
 assert.ok((await page.locator("#manuscript-detail a").first().getAttribute("href")).startsWith("https://"));

 assert.deepEqual(errors,[]);
 console.log((process.env.BROWSER||"chromium")+" end-to-end passed:",status,"TSV rows",lines.length);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
