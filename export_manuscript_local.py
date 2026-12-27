"""Export manuscript evidence into a local browser copy, never into public site."""
import argparse
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from tf.fabric import Fabric
from align_proiel import correspondence

def export(wulfila, ud, proiel, output):
    output=output.resolve()
    local=Path("local").resolve()
    if not output.is_relative_to(local) or output==local or output.exists():
        raise ValueError("Choose a new directory under local/; public site export is forbidden")
    w=Fabric(locations=str(wulfila),silent="deep").loadAll()
    u=Fabric(locations=str(ud),silent="deep").load("sent_id word")
    assert w and u
    slots=correspondence(ET.parse(proiel).getroot(),u)
    result={}
    def f(name,n):
        return w.Fs(name).v(n) if name in w.Fall() else None
    def parents(n):
        while True:
            p=w.E.xml_parent.f(n)
            if not p:return
            n,=p
            yield n
    def reading(n):
        return dict(id=f("attr_xml_id",n),witnesses=[f("attr_xml_id",x) for x in w.E.reading_witness.f(n)],
                    words=[dict(id=f("attr_xml_id",x),form=f("word_form",next(iter(w.E.tei_correspondence.f(x))))) 
                           for x in sorted(w.L.d(n,otype="edition_w"),key=lambda x:tuple(reversed([f("xml_ordinal",p) for p in (x,*parents(x))])))
                           if n in parents(x)])
    for link in w.F.otype.s("proiel_link"):
        pid=f("proiel_id",link)
        if pid not in slots:continue
        word,=w.E.wulfila_word.f(link)
        tei,=w.E.tei_correspondence.t(word)
        ancestors=list(parents(tei))
        pages=[]
        for p in w.E.word_page.f(word):
            pages.append(dict(label=f("attr_n",p),witness=f("attr_ed",p),
                              facsimiles=[url for i in (1,2) if (url:=f("facsimile_url_"+str(i),p))]))
        apps=[]
        for n in ancestors:
            if w.F.otype.v(n)=="edition_app":
                apps.append(dict(id=f("attr_xml_id",n),readings=[reading(r) for r in w.E.xml_parent.t(n) if w.F.otype.v(r)=="edition_rdg"]))
        item=dict(word=f("attr_id",word),form=f("word_form",word),proiel_id=pid,
                  match=f("proiel_match_status",link),pages=pages,apparatus=apps)
        for slot in slots[pid]:
            assert str(slot) not in result
            result[str(slot)]=item
    assert len(result)>50000
    assert sum(bool(v["pages"]) for v in result.values())>10000
    assert any(p["facsimiles"] for v in result.values() for p in v["pages"]), "Build Wulfila with --facsimile"
    assert any(a["readings"] for v in result.values() for a in v["apparatus"])
    shutil.copytree("site",output)
    (output/"manuscript-local.json").write_text(json.dumps(dict(scope="local only",source="Project Wulfila",method="Original PROIEL identifiers; derived page membership",links=result),ensure_ascii=False),encoding="utf-8")
    from wulfila_lexical_export import lexical_export
    (output/"wulfila-lexical-local.json").write_text(json.dumps(lexical_export(w),ensure_ascii=False),encoding="utf-8")
    print("Local manuscript browser:",output,len(result),"UD slots;",sum(bool(v["pages"]) for v in result.values()),"with page evidence")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wulfila",type=Path,default=Path("local/wulfila"))
    p.add_argument("--ud",type=Path,default=Path("tf/ud-1.0"))
    p.add_argument("--proiel",type=Path,default=Path("sources/proiel/gothic-nt.xml"))
    p.add_argument("--output",type=Path,default=Path("local/manuscript-browser"))
    a=p.parse_args()
    export(a.wulfila,a.ud,a.proiel,a.output)
