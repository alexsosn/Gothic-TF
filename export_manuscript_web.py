"""Precompute manuscript evidence; retain the unmodified TEI as source."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import defaultdict

ROOT=Path("site/wulfila-source")
XML_ID="{http://www.w3.org/XML/1998/namespace}id"
def tag(n):return n.tag.rsplit("}",1)[-1]
def children(n,name):return [c for c in n if tag(c)==name]
def tree(n):
    return dict(tag=tag(n),attrs=dict(n.attrib),text=n.text or "",tail=n.tail or "",children=[tree(c) for c in n])
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
def main():
    tokens=ET.parse(ROOT/"tokens.xml").getroot()
    analyses={}
    for b in children(tokens,"book"):
        for s in children(b,"segment"):
            for n in children(s,"token"):
                key=n.attrib["id"]
                assert key not in analyses
                analyses[key]=dict(book=b.get("id"),segment=s.get("id"),witness=s.get("wit"),form=next(("".join(f.itertext()) for f in children(n,"form")),""),
                    groups=[dict(verified=a.get("verified"),options=[dict(ref=l.get("ref"),subtoken=l.get("subtoken"),tags=[t.get("ref") for t in children(l,"tag")]) for l in children(a,"lemma")]) for a in children(n,"analysis")],subtokens=[tree(x) for x in children(n,"subtokens")])
    root=ET.parse(ROOT/"edition.xml").getroot()
    facsimiles=json.loads((ROOT/"facsimile-links.json").read_text())
    parents={c:n for n in root.iter() for c in n}
    def ancestors(n):
        while n in parents:
            n=parents[n]
            yield n
    def witness(n):
        for p in ancestors(n):
            if tag(p)=="rdg":
                refs=p.get("wit","").split()
                return refs[0].lstrip("#") if len(refs)==1 else None
        return None
    words={}
    pages=defaultdict(list)
    current={}
    apps={}
    def add(key,page):
        if page not in pages[key]:pages[key].append(page)
    for n in root.iter():
        kind=tag(n)
        if kind=="w":
            key=n.attrib[XML_ID]
            assert key in analyses and key not in words
            words[key]=n
            wit=witness(n)
            if wit in current:add(key,current[wit])
        elif kind=="pb":
            ed=n.get("ed")
            if not ed:continue
            wit=witness(n)
            if wit and wit!=ed:
                current.pop(ed,None)
                continue
            label=n.get("n")
            page=dict(label=label,witness=ed,facsimiles=facsimiles.get(label,[]) if ed=="CA" else [])
            current[ed]=page
            for p in ancestors(n):
                if tag(p)=="w":
                    if wit==ed:add(p.attrib[XML_ID],page)
                    break
        elif kind=="app":
            apps[n]=dict(id=n.get(XML_ID),readings=[dict(id=r.get(XML_ID),witnesses=[x.lstrip("#") for x in r.get("wit","").split()],words=[dict(id=w.attrib[XML_ID],form=analyses[w.attrib[XML_ID]]["form"]) for w in r.iter() if tag(w)=="w"]) for r in children(n,"rdg")])
    assert len(analyses)==len(words)==67404
    assert len(apps)==3801 and len(pages)>30000
    target=ROOT/"evidence-books"
    target.mkdir(exist_ok=True)
    total=0
    for path in sorted((ROOT/"lexical-books").glob("*.json")):
        links=json.loads(path.read_text())
        rows={}
        for slot,link in links.items():
            key=link["word"]
            a=analyses[key]
            assert a["segment"]==link["segment"] and a["witness"]==link["witness"]
            rows[key]=dict(analysis=a,pages=pages.get(key,[]),apparatus=[apps[p] for p in ancestors(words[key]) if p in apps])
        write(target/path.name,rows)
        total+=len(rows)
    assert total>50000
    print("Manuscript evidence:",total,"book-local records;",len(pages),"TEI words with page membership;",len(apps),"apparatus entries;",sum(p.stat().st_size for p in target.glob("*.json")),"bytes")
if __name__=="__main__":main()
