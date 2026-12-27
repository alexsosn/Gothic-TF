"""Build a local research projection of Gothic PROIEL and SBLGNT MorphGNT.

This is not a replacement for either full source graph. No data are published.
"""
import argparse
from collections import defaultdict
from pathlib import Path
from tf.fabric import Fabric
from align_sblgnt import sources, source_links, align, reference
import hashlib

def build(source, target, output, lemma_recovery=False):
    gothic, greek = sources(source)
    mapping = align(gothic, greek, target, lemma_recovery=lemma_recovery)
    links = source_links(gothic, greek)
    api = Fabric(locations=str(target)).load("book chapter verse morph_word_form morph_lemma morph_pos morph_tense morph_mood morph_person morph_voice morph_case morph_number morph_gender morph_degree morph_source_pos morph_source_parsing morph_morphology")
    if not api:
        raise RuntimeError("Cannot load SBLGNT")
    nf, ef = defaultdict(dict), defaultdict(dict)
    groups = defaultdict(set)
    ids = {}
    n = 0
    def add(kind, key, attrs, ref):
        nonlocal n
        n += 1
        ids[kind,key] = n
        nf["otype"][n] = "unit"
        for k,v in attrs.items():
            if v is not None:
                nf[k][n] = v
        groups[kind,key].add(n)
        if ref:
            for i,typ in enumerate(("book","chapter","verse"),1):
                groups[typ,ref[:i]].add(n)
    def proiel_features(t, root, prefix):
        attrs = {prefix+k.replace("-","_"):v for k,v in t.attrib.items()}
        code = t.get("morphology")
        if code:
            fields = root.findall("annotation/morphology/field")
            if len(code) != len(fields):
                raise ValueError(f"Unexpected morphology length for {t.get('id')}")
            for char, field in zip(code, fields):
                if char == "-":
                    continue
                tag = field.get("tag")
                values = {v.get("tag"):v.get("summary") for v in field.findall("value")}
                if char not in values:
                    raise ValueError(f"Unknown morphology {tag}={char} on {t.get('id')}")
                attrs[prefix+"morph_"+tag] = values[char]
        return attrs
    for t in gothic.iter("token"):
        add("gothic_token",t.get("id"),proiel_features(t,gothic,"got_"),reference(t.get("citation-part")))
    for t in greek.iter("token"):
        add("tischendorf_token",t.get("id"),proiel_features(t,greek,"grc_"),reference(t.get("citation-part")))
    # Keep sentence and division membership independently for each edition.
    for root,kind,prefix in ((gothic,"gothic_token","got"),(greek,"tischendorf_token","grc")):
        for source in root.findall("source"):
            source_slots = set()
            for div in source.findall("div"):
                div_slots = set()
                for sentence in div.findall("sentence"):
                    key = (source.get("id"),div.get("id"),sentence.get("id"))
                    slots = {ids[kind,t.get("id")] for t in sentence.findall("token")}
                    assert slots and (prefix+"_sentence",key) not in groups
                    groups[prefix+"_sentence",key] = slots
                    div_slots.update(slots)
                key = (source.get("id"),div.get("id"))
                assert div_slots and (prefix+"_division",key) not in groups
                groups[prefix+"_division",key] = div_slots
                source_slots.update(div_slots)
            if source_slots:
                groups[prefix+"_source",source.get("id")] = source_slots
    for w in api.F.otype.s("morph_word"):
        attrs = {f:api.Fs(f).v(w) for f in ("morph_word_form","morph_lemma","morph_pos","morph_tense","morph_mood","morph_person","morph_voice","morph_case","morph_number","morph_gender","morph_degree","morph_source_pos","morph_source_parsing","morph_morphology")}
        attrs["sblgnt_node"] = w
        add("sblgnt_word",w,attrs,api.T.sectionFromNode(w))
    nodes = {}
    for (typ,key),slots in sorted(groups.items(),key=lambda x:(x[0][0],min(x[1]))):
        n += 1
        nodes[typ,key] = n
        nf["otype"][n] = typ
        ef["oslots"][n] = slots
        if typ in ("book","chapter","verse"):
            nf[typ][n] = key[-1]
        elif (typ,key) in ids:
            slot = ids[typ,key]
            for f in list(nf):
                if f != "otype" and slot in nf[f]:
                    nf[f][n] = nf[f][slot]
    # Preserve dependency, secondary dependency and antecedent edges in each
    # source graph. The original source attributes remain on token nodes.
    for root,kind,prefix in ((gothic,"gothic_token","got"),(greek,"tischendorf_token","grc")):
        for t in root.iter("token"):
            node = nodes[kind,t.get("id")]
            relations = []
            if t.get("head-id"):
                relations.append(("dependency",t.get("head-id"),t.attrib["relation"]))
            if t.get("antecedent-id"):
                relations.append(("antecedent",t.get("antecedent-id"),"antecedent"))
            relations.extend(("slash",s.attrib["target-id"],s.attrib["relation"]) for s in t.findall("slash"))
            for feature,target_id,label in relations:
                dest = nodes[kind,target_id]
                targets = ef[prefix+"_"+feature].setdefault(node,{})
                assert dest not in targets or targets[dest]==label
                targets[dest] = label
    for g,t in links:
        ef["proiel_alignment"][nodes["gothic_token",g.get("id")]] = {nodes["tischendorf_token",t.get("id")]:"source"}
    for key, pairs in mapping.items():
        ef["edition_alignment"][nodes["tischendorf_token",key]] = {nodes["sblgnt_word",w]:status for w,status in pairs}
    nf["display"] = {slot: nf["got_form"].get(slot,nf["grc_form"].get(slot,nf["morph_word_form"].get(slot,""))) + " " for slot in ids.values()}
    digest = hashlib.sha256()
    for p in sorted(target.glob("*.tf")):
        if p.is_file():
            digest.update(p.name.encode()+b"\0"+hashlib.sha256(p.read_bytes()).digest())
    md = {"":{"scope":"local bilingual research projection","sblgntGraphSHA256":digest.hexdigest(),"lemmaRecovery":str(lemma_recovery)},
          "otext":{"sectionTypes":"book,chapter,verse","sectionFeatures":"book,chapter,verse","fmt:text-orig-full":"{display}"},
          "oslots":{"valueType":"int","edgeValues":False}}
    for f in nf:
        md[f] = {"valueType":"int" if f in ("chapter","verse","sblgnt_node") else "str"}
    for f in ef:
        if f == "oslots":
            continue
        md[f] = {"valueType":"str","edgeValues":True}
    output.mkdir(parents=True,exist_ok=False)
    if not Fabric(locations=str(output)).save(nodeFeatures=dict(nf),edgeFeatures=dict(ef),metaData=md):
        raise RuntimeError("Save failed")
    loaded = Fabric(locations=str(output)).loadAll()
    assert loaded
    for f in ef:
        if f == "oslots":
            continue
        assert {k:dict(v) for k,v in loaded.Es(f).items()} == ef[f], f
    assert len(loaded.F.otype.s("gothic_token")) == 57211
    assert len(loaded.F.otype.s("sblgnt_word")) == 137554
    assert len(loaded.F.otype.s("got_sentence")) == 5457
    assert sum(map(len,ef["got_slash"].values())) == 5385
    for prefix in ("got","grc"):
        for feature in ("dependency","slash","antecedent"):
            print("Syntax",prefix,feature,sum(map(len,ef.get(prefix+"_"+feature,{}).values())))
        assert ef[prefix+"_dependency"]
    result = loaded.S.search("gothic_token\n-proiel_alignment> tischendorf_token\n-edition_alignment=mandatory_lcs> sblgnt_word",limit=10)
    assert result
    print("Validated bilingual graph:",n,"nodes; bilingual query returned",len(result),"bounded matches")

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("sources/proiel"))
    p.add_argument("--sblgnt",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--lemma-recovery",action="store_true")
    a=p.parse_args()
    build(a.source,a.sblgnt,a.output,a.lemma_recovery)
