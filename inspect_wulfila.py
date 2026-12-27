"""Local source inventory and conservative legacy-ID audit for Project Wulfila."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from convert_ud import download
from inspect_proiel import URL

BASE = "https://www.wulfila.be/gothic/text/data/"
FILES = {name: BASE+name for name in ("edition.xml","tokens.xml","lemmas.xml","grammar.xml")}
FILES["dictionary.xml"] = "https://www.wulfila.be/lib/streitberg/1910/text/dictionary.xml"

def audit(directory, proiel_path):
    directory.mkdir(parents=True,exist_ok=True)
    roots = {}
    for name,url in FILES.items():
        path = directory/name
        if not path.exists():
            download(url,path)
        roots[name] = ET.parse(path).getroot()
        print(name, "sha256", hashlib.sha256(path.read_bytes()).hexdigest())
        print(name, "elements", dict(Counter(e.tag.rsplit("}",1)[-1] for e in roots[name].iter())))
    # Report structural signatures only, without reproducing source text.
    for name in ("tokens.xml","lemmas.xml","grammar.xml","dictionary.xml"):
        signatures = Counter()
        for e in roots[name].iter():
            if e.tag in ("analysis","lemma","tag","pos","inflection","class","streitberg","entry","sense","xref","st"):
                signatures[(e.tag,tuple(sorted(e.attrib)),tuple(sorted({ch.tag for ch in e})))] += 1
        print("Structural signatures",name,dict(signatures))
        for tag in ("pos","inflection","class","tag","streitberg","lemma","entry","xref"):
            examples = [dict(e.attrib) for e in roots[name].iter(tag) if e.attrib][:3]
            if examples:
                print("Attribute examples",name,tag,examples)
    # Dictionary may be namespaced; inspect coordinates without logging text.
    for tag in ("entry","xref","form"):
        elements = [e for e in roots["dictionary.xml"].iter() if e.tag.rsplit("}",1)[-1]==tag]
        print("Dictionary signatures",tag,dict(Counter(tuple(sorted(e.attrib)) for e in elements)))
        print("Dictionary attribute samples",tag,[dict(e.attrib) for e in elements if e.attrib][:8])
    # Audit grammar definitions rather than infer features from tag IDs.
    for e in roots["grammar.xml"].iter():
        if e.tag in ("tag","pos","class") and e.get("id"):
            print("Grammar definition",e.tag,e.get("id"),e.get("paradigm"),
                  [(x.tag,dict(x.attrib),"".join(x.itertext()).strip()) for x in e.findall("name")])
    # Inspect page-break scopes and facsimile pointers before deriving ranges.
    root = roots["edition.xml"]
    parents = {child:parent for parent in root.iter() for child in parent}
    local = lambda e: e.tag.rsplit("}",1)[-1]
    pages = [e for e in root.iter() if local(e)=="pb"]
    print("Page break attribute signatures",dict(Counter(tuple(sorted(e.attrib)) for e in pages)))
    print("Page break parent signatures",dict(Counter(local(parents[e]) for e in pages)))
    for e in pages[:12]:
        print("Page break sample",dict(e.attrib),[(local(p),dict(p.attrib)) for p in (parents[e],parents.get(parents[e],root))])
    print("Facsimile attribute count",sum("facs" in e.attrib for e in root.iter()))
    tokens = {}
    segments = {}
    counts = Counter()
    for book in roots["tokens.xml"].findall("book"):
        for seg in book.findall("segment"):
            sid = seg.get("id")
            assert sid and sid not in segments
            segments[sid] = seg
            counts["segments"] += 1
            counts["segment_type_"+seg.get("type","")] += 1
            for token in seg.findall("token"):
                tid = token.get("id")
                assert tid and tid not in tokens
                tokens[tid] = (seg,token)
                counts["tokens"] += 1
                counts["verified_analysis"] += token.find("analysis[@verified]") is not None
                counts["analysis_lemmas"] += len(token.findall("analysis/lemma"))
                counts["emendation"] += token.find("emendation") is not None
                counts["subtokens"] += len(token.findall("subtokens/st"))
    ids = {e.get("{http://www.w3.org/XML/1998/namespace}id") for e in roots["edition.xml"].iter()}
    counts["tokens_with_tei_id"] = len(tokens.keys() & ids)
    counts["segments_with_tei_id"] = len(segments.keys() & ids)
    lemma_ids = {e.get("id") for e in roots["lemmas.xml"].findall("lemma")}
    counts["unresolved_lemma_refs"] = sum(l.get("ref") not in lemma_ids for _,t in tokens.values() for l in t.findall("analysis/lemma"))
    print("Wulfila inventory:",dict(counts))
    if not proiel_path.exists():
        proiel_path.parent.mkdir(parents=True,exist_ok=True)
        download(URL,proiel_path)
    stats = Counter()
    for t in ET.parse(proiel_path).getroot().iter("token"):
        raw = t.get("foreign-ids","")
        match = re.fullmatch(r"segment_id=(\d+),token_id=(\d+),witness=([^,]+)",raw)
        if not match:
            stats["no_parseable_legacy_id"] += 1
            continue
        stats["legacy_id"] += 1
        sid,tid,wit = match.groups()
        pair = tokens.get("T"+tid)
        if pair is None:
            stats["missing_token_id"] += 1
            continue
        seg,token = pair
        stats["token_id_found"] += 1
        if seg.get("id") != "S"+sid or seg.get("wit") != wit:
            stats["segment_or_witness_mismatch"] += 1
            continue
        stats["segment_and_witness_match"] += 1
        if token.findtext("form") == t.get("form"):
            stats["exact_form_match"] += 1
        else:
            stats["form_mismatch"] += 1
    print("Legacy PROIEL correspondence audit:",dict(stats))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("sources/wulfila"))
    p.add_argument("--proiel",type=Path,default=Path("sources/proiel/gothic-nt.xml"))
    a=p.parse_args()
    audit(a.source,a.proiel)
