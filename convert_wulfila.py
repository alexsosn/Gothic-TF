"""Local native Wulfila graph preserving XML element identities and hierarchy.

Each textual token owns a slot. Nontextual lexical and grammar records have
independent metadata slots, never fabricated word occurrences. Nested source
elements become typed nodes with scalar attributes, text/tail and parent edges.
"""
import argparse
from collections import defaultdict, Counter
import hashlib
import re
from inspect_proiel import URL, REV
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

def build(directory, output, proiel_path=None, facsimile=False):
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
        if typ == "dictionary_entry" and "attr_dbref" in attrs:
            resolve(n,"dictionary_lemma","lex",attrs["attr_dbref"])
        if typ == "lex" and "attr_parent" in attrs:
            resolve(n,"lex_parent","lex",attrs["attr_parent"])
        if typ == "tokens_lemma" and "attr_ref" in attrs:
            targets = by_id.get(("lemmas",attrs["attr_ref"]),[])
            if len(targets)==1:
                ef["lemma_reference"][n] = {node_ids[targets[0]]}
            else:
                nf["unresolved_lemma_ref"][n] = attrs["attr_ref"]
    # Derive page membership in TEI document order, separately per witness.
    # A page milestone inside a word may link that word to two pages.
    current_page = {}
    word_context = {}
    counts = Counter()
    ancestors = []
    for i,(typ,slots,attrs,parent) in enumerate(records):
        if attrs["xml_source"] != "edition":
            continue
        while ancestors and ancestors[-1] != parent:
            ancestors.pop()
        if typ == "edition_rdg":
            pass
        witness = next((records[a][2].get("attr_wit") for a in reversed(ancestors)
                        if records[a][0]=="edition_rdg" and records[a][2].get("attr_wit")),None)
        if witness:
            witnesses = witness.split()
            witness = witnesses[0].lstrip("#") if len(witnesses)==1 else None
        if typ == "edition_pb":
            ed = attrs.get("attr_ed")
            if ed:
                if witness and ed != witness:
                    counts["witness_mismatch"] += 1
                else:
                    n = node_ids[i]
                    resolve_targets = by_id.get(("edition",ed),[])
                    if len(resolve_targets)==1 and records[resolve_targets[0]][0]=="edition_witness":
                        ef["page_witness"][n] = {node_ids[resolve_targets[0]]}
                    current_page[ed] = n
                    word = next((a for a in reversed(ancestors) if records[a][0]=="edition_w"),None)
                    if word is not None and witness==ed:
                        target = next(iter(ef["tei_correspondence"][node_ids[word]]))
                        ef["word_page"].setdefault(target,set()).add(n)
                        counts["internal_break"] += 1
        elif typ == "edition_w":
            target = next(iter(ef["tei_correspondence"][node_ids[i]]))
            if witness and witness in current_page:
                ef["word_page"].setdefault(target,set()).add(current_page[witness])
            else:
                counts["no_preceding_page"] += 1
        ancestors.append(i)
    print("Page membership audit:",dict(counts))
    print("Page witness links:",len(ef["page_witness"]),
          "words linked:",len(ef["word_page"]),
          "multiple pages:",sum(len(v)>1 for v in ef["word_page"].values()))
    assert all(nf["otype"][n]=="word" and all(nf["otype"][p]=="edition_pb" for p in pages)
               for n,pages in ef["word_page"].items())
    assert len(ef["word_page"]) > 0
    if facsimile:
        from facsimile import links, page_key, INDEX
        index = links(directory)
        for n in nf["otype"]:
            if nf["otype"][n]=="edition_pb" and nf["attr_ed"].get(n)=="CA":
                urls = sorted(index.get(page_key(nf["attr_n"].get(n,"")),()))
                # Separate scalar features for the two photographic variants.
                if 0 < len(urls) <= 2:
                    for j,url in enumerate(urls,1):
                        nf["facsimile_url_"+str(j)][n] = url
        print("Facsimile linked pages:",len(nf.get("facsimile_url_1",{})))
        assert nf.get("facsimile_url_1")
    # External PROIEL IDs live on typed occurrence-link nodes, not edges
    # to nonexistent nodes in another TF graph.
    if proiel_path is not None:
        if not proiel_path.exists():
            proiel_path.parent.mkdir(parents=True,exist_ok=True)
            download(URL,proiel_path)
        segments = {}
        for book in roots["tokens.xml"].findall("book"):
            for seg in book.findall("segment"):
                for tok in seg.findall("token"):
                    segments[tok.get("id")] = (seg,tok)
        bridge = []
        for tok in ET.parse(proiel_path).getroot().iter("token"):
            match = re.fullmatch(r"segment_id=(\d+),token_id=(\d+),witness=([^,]+)",tok.get("foreign-ids",""))
            if not match:
                continue
            sid,tid,wit = match.groups()
            key = "T"+tid
            seg,word = segments[key]
            assert seg.get("id")=="S"+sid and seg.get("wit")==wit
            target, = typed_ids["word",key]
            bridge.append((target,tok.get("id"),tok.get("form") or "",
                           "exact_form" if word.findtext("form")==tok.get("form") else "form_differs"))
        assert len(bridge)==53549
        assert len({pid for _,pid,_,_ in bridge})==53549
        assert sum(status=="exact_form" for _,_,_,status in bridge)==53419
        for offset,(target,pid,form,status) in enumerate(bridge,1):
            n = nslots+len(records)+offset
            nf["otype"][n] = "proiel_link"
            nf["proiel_id"][n] = pid
            nf["proiel_form"][n] = form
            nf["proiel_match_status"][n] = status
            ef["oslots"][n] = ef["oslots"][target]
            ef["wulfila_word"][n] = {target}
        print("PROIEL bridge:",len(bridge),"links, 130 differing forms")
    md = {"":{"source":"Project Wulfila","scope":"local source-native conversion"},
          "otext":{"fmt:text-orig-full":"{display}"}}
    if proiel_path is not None:
        md[""]["proielRevision"] = REV
        md[""]["proielSHA256"] = hashlib.sha256(proiel_path.read_bytes()).hexdigest()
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
    if proiel_path is not None:
        assert len(api.F.otype.s("proiel_link"))==53549
    print("Validated Wulfila native graph:",len(nf["otype"]),"nodes;",nslots,"slots")
    print("Unresolved lemma references:",len(nf["unresolved_lemma_ref"]))
    for feature in ("tag_reference","pos_reference","inflection_reference","lex_parent"):
        print("Semantic links",feature,len(ef.get(feature,{})),
              "unresolved",len(nf.get("unresolved_"+feature,{})))
    print("Dictionary lemma links:",len(ef.get("dictionary_lemma",{})),
          "unresolved",len(nf.get("unresolved_dictionary_lemma",{})))
    assert len(ef.get("dictionary_lemma",{}))+len(nf.get("unresolved_dictionary_lemma",{})) == 3573
    assert len(ef.get("tag_reference",{}))+len(nf.get("unresolved_tag_reference",{})) == 101896
    assert len(ef.get("pos_reference",{}))+len(nf.get("unresolved_pos_reference",{})) == 3655
    assert len(ef.get("inflection_reference",{}))+len(nf.get("unresolved_inflection_reference",{})) == 3655
    assert len(ef.get("tag_reference",{})) > 100000

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("sources/wulfila"))
    p.add_argument("--output",type=Path,default=Path("local/wulfila"))
    p.add_argument("--proiel",type=Path)
    p.add_argument("--facsimile",action="store_true")
    a=p.parse_args()
    build(a.source,a.output,a.proiel,a.facsimile)
