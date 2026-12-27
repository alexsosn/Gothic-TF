const assert=require("node:assert/strict");
const {normalize,candidates,align}=require("../site/edition-alignment.js");
assert.equal(normalize("Λόγος"),normalize("λογοσ"));
assert.deepEqual(candidates(["α","β"],["α","β"]),[{i:0,j:0,status:"mandatory_lcs"},{i:1,j:1,status:"mandatory_lcs"}]);
assert.deepEqual(candidates(["α"],["α","α"]),[{i:0,j:0,status:"ambiguous_lcs"},{i:0,j:1,status:"ambiguous_lcs"}]);
assert.deepEqual(candidates(["α"],["β"]),[]);
const left=[{form:"καί",lemma:"καί"},{form:"λόγος",lemma:"λόγος"},{form:"ἐστίν",lemma:"εἰμί"}];
const right=[{word:"καί",lemma:"καί"},{word:"λόγου",lemma:"λόγος"},{word:"ἐστίν",lemma:"εἰμί"}];
assert.ok(align(left,right).some(p=>p.i===1&&p.j===1&&p.status==="unique_lemma_gap"));
assert.ok(!align([{form:"α",lemma:"λ"},{form:"β",lemma:"λ"}],[{word:"γ",lemma:"λ"}]).length);
assert.ok(!align([{form:"α",lemma:"λ"},{form:"β",lemma:"μ"}],[{word:"γ",lemma:"μ"},{word:"δ",lemma:"λ"}]).length);
console.log("Edition alignment regression tests passed");

assert.equal(normalize("ᾧ"),"ωι");
assert.notEqual(normalize("ᾧ"),normalize("ὧ"));
