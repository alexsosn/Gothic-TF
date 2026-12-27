"""Corpus-wide parity audit: published MorphGNT TF and original PROIEL context."""
import json
import subprocess
from collections import Counter
from pathlib import Path
from tf.fabric import Fabric
from align_greek import candidates, lemma_gap_candidates

def main():
    source=json.loads(Path("site/proiel-alignment.json").read_text(encoding="utf-8"))
    api=Fabric(locations="sources/sblgnt/tf/morphgnt-v6.12",silent="deep").load("book chapter verse word lemma")
    assert api
    records=[]
    expected=[]
    counts=Counter()
    for v in api.F.otype.s("verse"):
        ref=":".join(map(str,api.T.sectionFromNode(v)))
        left=source["verses"].get(ref)
        if not left:
            continue
        right=[dict(word=api.F.word.v(w),lemma=api.F.lemma.v(w)) for w in api.L.d(v,otype="word")]
        a=[t["form"] for t in left]
        b=[t["word"] for t in right]
        pairs=candidates(a,b)
        pairs.update(lemma_gap_candidates(a,b,[t.get("lemma") for t in left],[t.get("lemma") for t in right],pairs))
        records.append(dict(ref=ref,left=left,right=right))
        expected.append(sorted([i,j,status] for (i,j),status in pairs.items()))
        counts.update(pairs.values())
    assert len(records)>7000, len(records)
    js="""const fs=require('node:fs');const a=require('./site/edition-alignment.js');
    const rows=JSON.parse(fs.readFileSync(0,'utf8'));
    process.stdout.write(JSON.stringify(rows.map(r=>a.align(r.left,r.right).map(p=>[p.i,p.j,p.status]))));"""
    proc=subprocess.run(["node","-e",js],input=json.dumps(records,ensure_ascii=False),text=True,encoding="utf-8",capture_output=True,check=True)
    actual=json.loads(proc.stdout)
    assert len(actual)==len(expected)
    for r,x,y in zip(records,actual,expected):
        if sorted(x)!=y:
            raise AssertionError((r["ref"],sorted(x),y))
    print("Corpus-wide Python/JavaScript parity:",len(records),"verses;",dict(counts))
if __name__=="__main__":
    main()
