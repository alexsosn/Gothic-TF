"""Native source graph: all XML tokens, including empty and XML-only tokens.

The original UD graph remains unchanged. External UD slot IDs are represented
by native scalar features on correspondence nodes, never by cross-graph edges.
"""
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET
import argparse
from tf.fabric import Fabric
from align_proiel import correspondence
from inspect_proiel import URL, REV
from convert_ud import download

def build(path, ud_dir, output):
    root = ET.parse(path).getroot()
    mapped = {}
    if ud_dir is not None:
        ud = Fabric(locations=str(ud_dir)).load("sent_id word")
        if not ud:
            raise RuntimeError("Cannot load UD")
        mapped = correspondence(root, ud)
    nf, ef = defaultdict(dict), defaultdict(dict)
    tokens, groups, ids = [], [], {}
    for source in root.findall("source"):
        source_slots = set()
        for div in source.findall("div"):
            div_slots = set()
            for sentence in div.findall("sentence"):
                slots = set()
                for token in sentence.findall("token"):
                    n = len(tokens)+1
                    tokens.append(token)
                    key = token.attrib["id"]
                    assert key not in ids, key
                    ids[key] = n
                    slots.add(n)
                    nf["otype"][n] = "token"
                    for k,v in token.attrib.items():
                        nf["proiel_"+k.replace("-","_")][n] = v
                    nf["token_kind"][n] = "surface" if "form" in token.attrib else "empty"
                    nf["display"][n] = (token.attrib.get("presentation-before","") +
                        token.attrib.get("form","") + token.attrib.get("presentation-after",""))
                    for ordinal, ud_slot in enumerate(mapped.get(key,()),1):
                        groups.append(("ud_link", {n}, {"ud_slot":ud_slot,"ud_part":ordinal}))
                groups.append(("sentence",slots,{"proiel_sentence_"+k.replace("-","_"):v for k,v in sentence.attrib.items()}))
                div_slots.update(slots)
            attrs = {"proiel_div_"+k.replace("-","_"):v for k,v in div.attrib.items()}
            attrs["proiel_div_title"] = div.findtext("title","")
            groups.append(("division",div_slots,attrs))
            source_slots.update(div_slots)
        attrs = {"proiel_source_"+k.replace("-","_"):v for k,v in source.attrib.items()}
        for child in source:
            if child.tag != "div":
                attrs["proiel_source_"+child.tag.replace("-","_")] = child.text or ""
        groups.append(("source",source_slots,attrs))
    def relation(feature, n, target, label):
        assert target in ids, (feature,n,target)
        edges = ef[feature].setdefault(n,{})
        dest = ids[target]
        assert dest not in edges or edges[dest]==label, (feature,n,target)
        edges[dest] = label
    for n, token in enumerate(tokens,1):
        a = token.attrib
        if a.get("head-id"):
            relation("proiel_dependency",n,a["head-id"],a["relation"])
        if a.get("antecedent-id"):
            relation("proiel_antecedent",n,a["antecedent-id"],"antecedent")
        for slash in token.findall("slash"):
            relation("proiel_slash",n,slash.attrib["target-id"],slash.attrib["relation"])
    n = len(tokens)
    for typ,slots,attrs in sorted(groups,key=lambda g:(g[0],min(g[1]))):
        n += 1
        nf["otype"][n] = typ
        ef["oslots"][n] = slots
        for k,v in attrs.items():
            nf[k][n] = v
    md = {"":{"source":URL,"sourceRevision":REV,"license":"CC BY-NC-SA 4.0"},
          "otext":{"fmt:text-orig-full":"{display}"},
          "oslots":{"valueType":"int","edgeValues":False}}
    for f in nf:
        md[f] = {"valueType":"int" if f in ("ud_slot","ud_part") else "str"}
    for f in ef:
        if f != "oslots":
            md[f] = {"valueType":"str","edgeValues":True}
    output.mkdir(parents=True,exist_ok=True)
    if not Fabric(locations=str(output)).save(nodeFeatures=dict(nf),edgeFeatures=dict(ef),metaData=md):
        raise RuntimeError("PROIEL save failed")
    api = Fabric(locations=str(output)).loadAll()
    if not api:
        raise RuntimeError("PROIEL load failed")
    assert len(api.F.otype.s("token")) == 57211
    assert len(api.F.otype.s("sentence")) == 5457
    assert len(api.F.otype.s("ud_link")) == (55336 if ud_dir is not None else 0)
    for f, values in nf.items():
        assert dict(api.Fs(f).items()) == values, f
    for f, values in ef.items():
        if f != "oslots":
            assert {k:dict(v) for k,v in api.Es(f).items()} == values, f
    for node, slots in ef["oslots"].items():
        assert set(api.E.oslots.s(node)) == slots, node
    print("Validated native PROIEL:",len(tokens),"tokens;",len(groups),"non-slot nodes")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=Path("sources/proiel/gothic-nt.xml"))
    parser.add_argument("--ud",type=Path,default=Path("tf/ud-1.0"))
    parser.add_argument("--source-only",action="store_true",help="Exclude derived UD correspondence nodes for independently licensed PROIEL release")
    parser.add_argument("--output",type=Path,default=Path("local/proiel-1.0"))
    args = parser.parse_args()
    args.source.parent.mkdir(parents=True,exist_ok=True)
    if not args.source.exists():
        download(URL,args.source)
    build(args.source,None if args.source_only else args.ud,args.output)

if __name__ == "__main__":
    main()
