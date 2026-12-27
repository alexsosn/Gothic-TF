"""Export independently licensed PROIEL source alignment, not a merged adaptation."""
import json
from pathlib import Path
from tf.fabric import Fabric
from align_proiel import correspondence
from align_sblgnt import sources, source_links, reference
from inspect_proiel import REV

def main():
    gothic, greek = sources(Path("sources/proiel"))
    api = Fabric(locations="tf/ud-1.0").load("sent_id word")
    if not api:
        raise RuntimeError("UD corpus unavailable")
    slots = correspondence(gothic, api)
    from collections import defaultdict
    verses = defaultdict(list)
    for t in greek.iter('token'):
        ref = reference(t.get('citation-part'))
        if ref and t.get('form'):
            verses[ref].append(t)
    contexts = {':'.join(map(str,k)): [dict(id=t.get('id'),form=t.get('form'),lemma=t.get('lemma')) for t in ts] for k,ts in verses.items()}
    import re
    wulfila = {}
    for g in gothic.iter("token"):
        m = re.fullmatch(r"segment_id=(\d+),token_id=(\d+),witness=([^,]+)",g.get("foreign-ids",""))
        if m:
            sid,tid,wit=m.groups()
            for slot in slots.get(g.get("id"),()):
                wulfila[str(slot)]=dict(word="T"+tid,segment="S"+sid,witness=wit,proiel_id=g.get("id"),form=g.get("form"))
    assert len(wulfila)>50000
    links = {}
    for g,t in source_links(gothic, greek):
        ref = reference(t.get("citation-part"))
        if not ref:
            continue
        for w in slots.get(g.get("id"), ()):
            if str(w) in links:
                raise ValueError("Duplicate UD alignment")
            links[str(w)] = dict(gothic_id=g.get("id"), greek_id=t.get("id"),
                                 ref=list(ref), form=t.get("form"), lemma=t.get("lemma"),
                                 split=len(slots[g.get("id")])>1)
    if len(links)<40000:
        raise ValueError("Unexpectedly low alignment coverage")
    data=dict(source="https://github.com/proiel/proiel-treebank",revision=REV,
              license="CC-BY-NC-SA-4.0",method="Original PROIEL alignment IDs; exact UD sentence/token correspondence; split tokens share source identity",
              links=links, verses=contexts, wulfila=wulfila)
    Path("site/proiel-alignment.json").write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("Validated source alignment:",len(links),"UD slots")

if __name__=="__main__":
    main()
