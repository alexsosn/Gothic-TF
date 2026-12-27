"""Local native Wulfila graph preserving XML element identities and hierarchy.

Each textual token owns a slot. Nontextual lexical and grammar records have
independent metadata slots, never fabricated word occurrences. Nested source
elements become typed nodes with scalar attributes, text/tail and parent edges.
"""
import argparse
from collections import defaultdict, Counter
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
from tf.fabric import Fabric
from inspect_wulfila import FILES
from convert_ud import download

HASHES = {
    "edition.xml":"ef5da62f5327d7acc88ccb78f3e8cca25fa242f18c9b5b9aa18791d032e68d86",
    "tokens.xml":"cf98ab057e5a4141ee9ca7701da518871f125b6299394db5feaad469263b6e85",
    "lemmas.xml":"5622a69fab420ec533059afcf48236c2073a86797984a7492fe9dfced6feb044",
    "grammar.xml":"b244730d4352f3b66416e73095952514c60f3068e5fde8ad48adeaafedc83f0c",
    "dictionary.xml":"6cf4b241c4d8fe4ef38eefa0256899e1d085e3fc915288825de27be5ff592986",
}

def load_sources(directory):
    directory.mkdir(parents=True,exist_ok=True)
    roots = {}
    for name,url in FILES.items():
        path = directory/name
        if not path.exists():
            download(url,path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[name]:
            raise ValueError(f"Unreviewed source revision: {name}")
        roots[name] = ET.parse(path).getroot()
    return roots

def build(directory, output):
    roots = load_sources(directory)
    nf, ef = defaultdict(dict), defaultdict(dict)
    records, by_id = [], {}
    nslots = 0

    def slot(kind, display=""):
        nonlocal nslots
        nslots += 1
        nf["otype"][nslots] = "unit"
        nf["unit_kind"][nslots] = kind
        nf["display"][nslots] = display
        return nslots

    def walk(e, source, inherited=None, parent=None, ordinal=1):
        tag = e.tag.rsplit("}",1)[-1]
        typ = source+"_"+tag
        if source == "tokens" and tag == "token":
            inherited = slot("word",(e.findtext("form") or "")+" ")
            typ = "word"
        elif source == "edition" and tag == "w":
            key = e.get("{http://www.w3.org/XML/1998/namespace}id")
            matches = by_id.get(("tokens",key),[])
            if len(matches) != 1:
                raise ValueError(f"Unresolved TEI word: {key}")
            inherited, = records[matches[0]][1]
        elif source == "lemmas" and parent is not None and records[parent][0] == "lemmas_lemmas" and tag == "lemma":
            inherited = slot("lexical_record")
            typ = "lex"
        elif source == "dictionary" and parent is not None and records[parent][0] == "dictionary_dictionary" and tag == "entry":
            inherited = slot("dictionary_record")
            typ = "dictionary_entry"
        idx = len(records)
        attrs = {"xml_tag":tag,"xml_source":source,"xml_ordinal":ordinal}
        if e.text is not None:
            attrs["xml_text"] = e.text
        if e.tail is not None:
            attrs["xml_tail"] = e.tail
        for k,v in e.attrib.items():
            key = k.replace("{http://www.w3.org/XML/1998/namespace}","xml_").replace("-","_")
            attrs["attr_"+key] = v
        if typ == "word":
            attrs["word_form"] = e.findtext("form") or ""
        records.append([typ,set(),attrs,parent])
        key = e.get("id") or e.get("{http://www.w3.org/XML/1998/namespace}id")
        if key:
            by_id.setdefault((source,key),[]).append(idx)
        slots = {inherited} if inherited else set()
        for i,child in enumerate(e,1):
            slots.update(walk(child,source,inherited,idx,i))
        if not slots:
            slots.add(slot("metadata"))
        records[idx][1] = slots
        return slots

    for source in ("tokens","lemmas","grammar","dictionary","edition"):
        # Root parent index is not necessarily zero in later documents.
        root = roots[source+".xml"]
        root_idx = len(records)
        walk(root,source)
        # Reclassify top-level lexical records independently of root index.
        for rec in records[root_idx+1:]:
            if rec[3] == root_idx:
                if source == "lemmas" and rec[0] == "lemmas_lemma":
                    rec[0] = "lex"
                if source == "dictionary" and rec[0] == "dictionary_entry":
                    rec[0] = "dictionary_entry"
    node_ids = {}
    for i,rec in sorted(enumerate(records),key=lambda p:(p[1][0],min(p[1][1]),p[0])):
        n = nslots+len(node_ids)+1
        node_ids[i] = n
        typ,slots,attrs,parent = rec
        nf["otype"][n] = typ
        ef["oslots"][n] = slots
        for k,v in attrs.items():
            nf[k][n] = v
    typed_ids = defaultdict(list)
    for i,(typ,slots,attrs,parent) in enumerate(records):
        if "attr_id" in attrs:
            typed_ids[typ,attrs["attr_id"]].append(node_ids[i])
    def resolve(n, feature, typ, key):
        targets = typed_ids.get((typ,key),[])
        if len(targets)==1:
            ef[feature][n] = {targets[0]}
        else:
            nf["unresolved_"+feature][n] = key
    for i,(typ,slots,attrs,parent) in enumerate(records):
        n = node_ids[i]
        if parent is not None:
            ef["xml_parent"][n] = {node_ids[parent]}
        if typ in ("edition_w","edition_ab","edition_seg") and "attr_xml_id" in attrs:
            targets = by_id.get(("tokens",attrs["attr_xml_id"]),[])
            if len(targets)==1:
                ef["tei_correspondence"][n] = {node_ids[targets[0]]}
        if typ == "edition_rdg" and "attr_wit" in attrs:
            for ref in attrs["attr_wit"].split():
                targets = by_id.get(("edition",ref.lstrip("#")),[])
                if len(targets)==1 and records[targets[0]][0]=="edition_witness":
                    ef["reading_witness"].setdefault(n,set()).add(node_ids[targets[0]])
                else:
                    # Preserve original attribute and report unresolved references.
                    nf["unresolved_witness"][n] = attrs["attr_wit"]
        if typ == "tokens_tag" and "attr_ref" in attrs:
            resolve(n,"tag_reference","grammar_tag",attrs["attr_ref"])
        if typ == "lemmas_pos":
            resolve(n,"pos_reference","grammar_pos",attrs.get("xml_text","").strip())
        if typ == "lemmas_inflection" and "attr_class" in attrs:
            resolve(n,"inflection_reference","grammar_class",attrs["attr_class"])
        if typ == "lex" and "attr_parent" in attrs:
            resolve(n,"lex_parent","lex",attrs["attr_parent"])
        if typ == "tokens_lemma" and "attr_ref" in attrs:
            targets = by_id.get(("lemmas",attrs["attr_ref"]),[])
            if len(targets)==1:
                ef["lemma_reference"][n] = {node_ids[targets[0]]}
            else:
                nf["unresolved_lemma_ref"][n] = attrs["attr_ref"]
    md = {"":{"source":"Project Wulfila","scope":"local source-native conversion"},
          "otext":{"fmt:text-orig-full":"{display}"}}
    md[""].update({"sha256_"+k.replace(".","_"):v for k,v in HASHES.items()})
    for f in nf:
        md[f] = {"valueType":"int" if f=="xml_ordinal" else "str"}
    for f in ef:
        md[f] = {"valueType":"int","edgeValues":False}
    output.mkdir(parents=True,exist_ok=False)
    if not Fabric(locations=str(output)).save(nodeFeatures=dict(nf),edgeFeatures=dict(ef),metaData=md):
        raise RuntimeError("TF save failed")
    api = Fabric(locations=str(output)).loadAll()
    assert api
    assert len(api.F.otype.s("word"))==67404
    assert len(api.F.otype.s("lex"))==3655
    assert len(api.F.otype.s("tokens_analysis"))==66728
    assert len(api.F.otype.s("dictionary_entry"))==3593
    assert len(api.F.otype.s("edition_w"))==67404
    assert len(api.F.otype.s("edition_app"))==3801
    assert len(api.F.otype.s("edition_rdg"))==4426
    assert len(api.F.otype.s("edition_pb"))==376
    assert len(api.F.otype.s("edition_witness"))==15
    assert sum(api.F.otype.v(n)=="edition_w" for n in ef["tei_correspondence"])==67404
    print("TEI witness links:",sum(map(len,ef["reading_witness"].values())))
    print("Unresolved witness attributes:",len(nf.get("unresolved_witness",{})))
    for f,values in nf.items():
        assert dict(api.Fs(f).items()) == values, f
    for f,values in ef.items():
        if f == "oslots":
            for n,slots in values.items():
                assert set(api.E.oslots.s(n)) == slots
        else:
            assert {n:set(v) for n,v in api.Es(f).items()} == values, f
    print("Validated Wulfila native graph:",nslots+len(records),"nodes;",nslots,"slots")
    print("Unresolved lemma references:",len(nf["unresolved_lemma_ref"]))
    for feature in ("tag_reference","pos_reference","inflection_reference","lex_parent"):
        print("Semantic links",feature,len(ef.get(feature,{})),
              "unresolved",len(nf.get("unresolved_"+feature,{})))
    assert len(ef.get("tag_reference",{}))+len(nf.get("unresolved_tag_reference",{})) == 101896
    assert len(ef.get("pos_reference",{}))+len(nf.get("unresolved_pos_reference",{})) == 3655
    assert len(ef.get("inflection_reference",{}))+len(nf.get("unresolved_inflection_reference",{})) == 3655
    assert len(ef.get("tag_reference",{})) > 100000

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("sources/wulfila"))
    p.add_argument("--output",type=Path,default=Path("local/wulfila"))
    a=p.parse_args()
    build(a.source,a.output)
