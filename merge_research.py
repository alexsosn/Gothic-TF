"""Local research graph merger; never publishes source data."""
import argparse
import xml.etree.ElementTree as ET
from align_proiel import correspondence
from wulfila_profile import normalize as normalize_wulfila
from collections import defaultdict
from pathlib import Path
from tf.fabric import Fabric

def merge(wulfila, parallel, output, ud=None, proiel=None):
    sources = {"wulfila": Fabric(locations=str(wulfila)).loadAll(),
               "parallel": Fabric(locations=str(parallel)).loadAll()}
    if ud is not None:
        if proiel is None:
            raise ValueError('UD integration requires original PROIEL XML')
        sources['ud'] = Fabric(locations=str(ud)).loadAll()
    assert all(sources.values())
    nf, ef = defaultdict(dict), defaultdict(dict)
    md = {"":{"scope":"local merged research graph"},
          "otext":{"fmt:text-orig-full":"{display}"}}
    maps = defaultdict(dict)
    next_node = 0
    for name,api in sources.items():
        for old in range(1,api.F.otype.maxSlot+1):
            next_node += 1
            maps[name][old] = next_node
            nf["otype"][next_node] = "unit"
            nf["source_slot"][next_node] = "yes"
            nf["display"][next_node] = (api.F.display.v(old) if "display" in api.Fall() else (api.F.word.v(old) or "")+(api.F.after.v(old) or "")) or ""
    for name,api in sources.items():
        types = sorted(set(api.F.otype.v(n) for n in range(api.F.otype.maxSlot+1,api.F.otype.maxNode+1)))
        for typ in types:
            for old in api.F.otype.s(typ):
                next_node += 1
                maps[name][old] = next_node
                nf["otype"][next_node] = name+"_"+typ
        for old,new in maps[name].items():
            nf["source_graph"][new] = name
            nf["source_node"][new] = old
            nf["source_otype"][new] = api.F.otype.v(old)
        for f in api.Fall():
            if f == "otype":
                continue
            target = name+"_"+f
            feature = api.Fs(f)
            nf[target] = {maps[name][n]:v for n,v in feature.items()}
            md[target] = dict(feature.meta)
        for f in api.Eall():
            feature = api.Es(f)
            if f == "oslots":
                for old,new in maps[name].items():
                    if old > api.F.otype.maxSlot:
                        ef["oslots"][new] = {maps[name][s] for s in feature.s(old)}
                continue
            target = name+"_"+f
            valued = feature.doValues
            ef[target] = {maps[name][n]:({maps[name][m]:v for m,v in dest.items()} if valued else {maps[name][m] for m in dest}) for n,dest in feature.items()}
            md[target] = dict(feature.meta)
            md[target]["edgeValues"] = valued
    w,p = sources["wulfila"],sources["parallel"]
    gothic = {p.F.got_id.v(n):n for n in p.F.otype.s("gothic_token")}
    for link in w.F.otype.s("proiel_link"):
        pid = w.F.proiel_id.v(link)
        target = gothic[pid]
        word, = w.E.wulfila_word.f(link)
        assert w.F.proiel_form.v(link)==(p.F.got_form.v(target) or "")
        ef["wulfila_proiel_bridge"].setdefault(maps["wulfila"][word],{})[maps["parallel"][target]] = w.F.proiel_match_status.v(link)
    assert sum(map(len,ef["wulfila_proiel_bridge"].values()))==53549
    md["wulfila_proiel_bridge"] = {"valueType":"str","edgeValues":True}
    if ud is not None:
        u = sources["ud"]
        mapped = correspondence(ET.parse(proiel).getroot(),u)
        for pid,words in mapped.items():
            dest = maps["parallel"][gothic[pid]]
            for ordinal,word in enumerate(words,1):
                ef["proiel_ud_bridge"].setdefault(dest,{})[maps["ud"][word]] = ordinal
        assert sum(map(len,ef["proiel_ud_bridge"].values())) == 55336
        assert len(ef["proiel_ud_bridge"]) == 55333
        md["proiel_ud_bridge"] = {"valueType":"int","edgeValues":True}
        print("UD bridge:",len(ef["proiel_ud_bridge"]),"PROIEL tokens, 55336 UD words")
    # Conservative common morphology: only unambiguous source categories.
    # Do not project one edition's morphology onto another via alignment.
    aliases = {
        "gender": ("gn", {"masculine":"m","feminine":"f","neuter":"n"}),
        "number": ("nu", {"singular":"sg","plural":"pl","dual":"du"}),
        "person": ("ps", {"first":"p1","second":"p2","third":"p3",
                           "first person":"p1","second person":"p2","third person":"p3"}),
        "tense": ("vt", {"present":"pres","past":"past"}),
        "case": ("case", {k:v for k,v in zip(
            ("nominative","accusative","dative","genitive","vocative","instrumental"),
            ("nom","acc","dat","gen","voc","ins"))}),
        "mood": ("mood", {v:v for v in ("indicative","subjunctive","optative","imperative","infinitive","participle")}),
        "voice": ("voice", {v:v for v in ("active","middle","passive")}),
        "degree": ("degree", {v:v for v in ("positive","comparative","superlative")}),
    }
    for prefix,kind,language in (("got","gothic_token","got"),("grc","tischendorf_token","grc")):
        for old in p.F.otype.s(kind):
            n = maps["parallel"][old]
            nf["languageISO"][n] = language
            for category,(alias,values) in aliases.items():
                source = "parallel_"+prefix+"_morph_"+category
                value = nf.get(source,{}).get(n)
                if value in values:
                    nf[alias][n] = values[value]
    greek_pos = {"adjective":"adjv","conjunction":"conj","adverb":"advb",
                 "interjection":"intj","noun":"subs","preposition":"prep","verb":"verb"}
    for old in p.F.otype.s("sblgnt_word"):
        n = maps["parallel"][old]
        nf["languageISO"][n] = "grc"
        for category,(alias,values) in aliases.items():
            value = nf.get("parallel_morph_"+category,{}).get(n)
            if value in values:
                nf[alias][n] = values[value]
        pos = nf.get("parallel_morph_pos",{}).get(n)
        if pos in greek_pos:
            nf["sp"][n] = greek_pos[pos]
    if ud is not None:
        for old in sources["ud"].F.otype.s("word"):
            n = maps["ud"][old]
            for alias in ("gn","nu","ps","vt","sp","languageISO"):
                value = nf.get("ud_"+alias,{}).get(n)
                if value is not None:
                    nf[alias][n] = value
            for alias,feature,values in (
                ("case","Case",{"Nom":"nom","Acc":"acc","Dat":"dat","Gen":"gen","Voc":"voc","Ins":"ins"}),
                ("mood","Mood",{"Ind":"indicative","Sub":"subjunctive","Opt":"optative","Imp":"imperative"}),
                ("mood","VerbForm",{"Inf":"infinitive","Part":"participle"}),
                ("voice","Voice",{"Act":"active","Mid":"middle","Pass":"passive"}),
                ("degree","Degree",{"Pos":"positive","Cmp":"comparative","Sup":"superlative"}),
            ):
                value = nf.get("ud_morph_"+feature,{}).get(n)
                if value in values:
                    existing = nf[alias].get(n)
                    if existing is not None and existing != values[value]:
                        del nf[alias][n]
                    else:
                        nf[alias][n] = values[value]
    normalize_wulfila(w,nf,maps["wulfila"])
    for alias in ("gn","nu","ps","vt","sp","languageISO","case","mood","voice","strength","degree","lexical_gender"):
        if alias in nf:
            md[alias] = {"valueType":"str","description":"Conservative BHSA-inspired source-local alias; original annotations remain authoritative"}
            print("Common morphology",alias,len(nf[alias]))
    for f in ("otype","display","source_graph","source_slot","source_otype"):
        md[f] = {"valueType":"str"}
    md["source_node"] = {"valueType":"int"}
    md["oslots"] = {"valueType":"int","edgeValues":False}
    output.mkdir(parents=True,exist_ok=False)
    assert Fabric(locations=str(output)).save(nodeFeatures=dict(nf),edgeFeatures=dict(ef),metaData=md)
    loaded = Fabric(locations=str(output)).loadAll()
    assert loaded
    for f,values in nf.items():
        assert dict(loaded.Fs(f).items())==values,f
    for f,values in ef.items():
        if f=="oslots":
            for n,slots in values.items():
                assert set(loaded.E.oslots.s(n))==slots
        else:
            assert dict(loaded.Es(f).items())==values,f
    result = loaded.S.search("wulfila_word\n-wulfila_proiel_bridge> parallel_gothic_token\n-parallel_proiel_alignment> parallel_tischendorf_token\n-parallel_edition_alignment=mandatory_lcs> parallel_sblgnt_word",limit=10)
    assert result
    if ud is not None:
        query = loaded.S.search("parallel_gothic_token\n-proiel_ud_bridge> unit source_graph=ud",limit=10)
        assert query
        print("UD bridge query:",len(query),"bounded matches")
    if "parallel_got_dependency" in ef and "parallel_grc_dependency" in ef:
        syntax = loaded.S.search("parallel_gothic_token\n-parallel_got_dependency> parallel_gothic_token",limit=10)
        assert syntax
        comparison = loaded.S.search("parallel_gothic_token\n-parallel_proiel_alignment> parallel_tischendorf_token\n-parallel_grc_dependency> parallel_tischendorf_token",limit=10)
        assert comparison
        print("Cross-language syntax query:",len(comparison),"bounded matches")
    print("Validated merged research graph:",next_node,"nodes; cross-graph query:",len(result),"bounded matches")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wulfila",type=Path,required=True)
    p.add_argument("--parallel",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--ud",type=Path)
    p.add_argument("--proiel",type=Path)
    a=p.parse_args()
    merge(a.wulfila,a.parallel,a.output,a.ud,a.proiel)
