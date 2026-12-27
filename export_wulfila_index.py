"""Derived lightweight Wulfila dictionary index; original XML remains authoritative."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict

def children(node, name):
    return [c for c in node if c.tag.rsplit("}",1)[-1]==name]

def main():
    root=Path("site/wulfila-source")
    lexemes={n.attrib["id"] for n in children(ET.parse(root/"lemmas.xml").getroot(),"lemma")}
    assert len(lexemes)==3655
    index={k:{"count":0,"forms":set()} for k in sorted(lexemes)}
    occurrences=defaultdict(list)
    tokens=ET.parse(root/"tokens.xml").getroot()
    seen=set()
    token_index={}
    heads={n.attrib["id"]:" ".join("".join(f.itertext()).strip() for f in children(n,"form")) for n in children(ET.parse(root/"lemmas.xml").getroot(),"lemma")}
    for b in children(tokens,"book"):
        for s in children(b,"segment"):
            for n in children(s,"token"):
                key=n.attrib["id"]
                assert key not in seen
                seen.add(key)
                form=next(("".join(f.itertext()) for f in children(n,"form")),"")
                candidates=sorted({l.get("ref") for a in children(n,"analysis") for l in children(a,"lemma") if l.get("ref") in lexemes})
                token_index[key]=dict(segment=s.get("id"),witness=s.get("wit"),candidates=candidates)
                for k in candidates:
                    index[k]["count"]+=1
                    index[k]["forms"].add(form)
                    occurrences[k].append(dict(id=key,form=form,book=b.get("id"),segment=s.get("id"),witness=s.get("wit"),ambiguous=len(candidates)>1))
    assert len(seen)==67404
    directory=root/"occurrences"
    directory.mkdir(exist_ok=True)
    def write(path,value):
        path.write_text(json.dumps(value,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    for k,item in index.items():
        assert k.isalnum(),k
        item["forms"]=sorted(item["forms"])
        if item["count"]:
            assert item["count"]==len(occurrences[k])
            write(directory/(k+".json"),occurrences[k])
    write(root/"dictionary-index.json",index)
    alignment=json.loads((root.parent/"proiel-alignment.json").read_text(encoding="utf-8"))
    corpus=json.loads((root.parent/"corpus.json").read_text(encoding="utf-8"))
    books=defaultdict(dict)
    contexts=defaultdict(list)
    rejected=0
    for sentence in corpus:
        for ordinal,t in enumerate(sentence["tokens"]):
            slot=str(t["id"])
            link=alignment.get("wulfila",{}).get(slot)
            if not link:continue
            record=token_index.get(link["word"])
            if not record or record["segment"]!=link["segment"] or record["witness"]!=link["witness"]:
                rejected+=1
                continue
            book=t["ref"].split("_",1)[0]
            books[book][slot]=dict(word=link["word"],segment=record["segment"],witness=record["witness"],lemmas=[dict(id=k,head=heads[k]) for k in record["candidates"]])
            window=sentence["tokens"][max(0,ordinal-5):ordinal+6]
            contexts[link["word"]].append(dict(id=t["id"],ref=t["ref"],context=[{k:w[k] for k in ("id","word","g_word_utf8")} for w in window]))
    assert sum(map(len,books.values()))>50000
    assert set(books)<=set(json.loads((root.parent/"corpus-books.json").read_text(encoding="utf-8")))
    target=root/"lexical-books"
    target.mkdir(exist_ok=True)
    for book,rows in books.items():
        assert book.isalnum(),book
        write(target/(book+".json"),rows)
    # Keep UD context excerpts separate from the Wulfila source occurrence records.
    context_dir=root.parent/"ud-contexts"
    context_dir.mkdir(exist_ok=True)
    total=0
    for lemma,rows in occurrences.items():
        linked={r["id"]:contexts[r["id"]] for r in rows if r["id"] in contexts}
        if linked:write(context_dir/(lemma+".json"),linked)
        total+=len(linked)
    assert sum(map(len,contexts.values()))==sum(map(len,books.values()))
    write(root/"concordance-index.json",{"lemmas":{k:sum(r["id"] in contexts for r in rows) for k,rows in occurrences.items()},"linked_occurrences":total})
    print("Context index:",total,"linked lemma occurrences;",len(list(context_dir.glob("*.json"))),"shards")
    print("Validated Wulfila lexical bridge:",sum(map(len,books.values())),"slots;",rejected,"rejected;",len(books),"books")
    print("Dictionary index:",len(index),"lexemes;",sum(i["count"] for i in index.values()),"candidate occurrences;",(root/"dictionary-index.json").stat().st_size,"bytes")

if __name__=="__main__":
    main()
