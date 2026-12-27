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
    for b in children(tokens,"book"):
        for s in children(b,"segment"):
            for n in children(s,"token"):
                key=n.attrib["id"]
                assert key not in seen
                seen.add(key)
                form=next(("".join(f.itertext()) for f in children(n,"form")),"")
                candidates=sorted({l.get("ref") for a in children(n,"analysis") for l in children(a,"lemma") if l.get("ref") in lexemes})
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
    print("Dictionary index:",len(index),"lexemes;",sum(i["count"] for i in index.values()),"candidate occurrences;",(root/"dictionary-index.json").stat().st_size,"bytes")

if __name__=="__main__":
    main()
