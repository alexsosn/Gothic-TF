"""Local research graph merger; never publishes source data."""
import argparse
from collections import defaultdict
from pathlib import Path
from tf.fabric import Fabric

def merge(wulfila, parallel, output):
    sources = {"wulfila": Fabric(locations=str(wulfila)).loadAll(),
               "parallel": Fabric(locations=str(parallel)).loadAll()}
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
            nf["display"][next_node] = api.F.display.v(old) or ""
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
    for f in ("otype","display","source_graph"):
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
    print("Validated merged research graph:",next_node,"nodes; cross-graph query:",len(result),"bounded matches")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wulfila",type=Path,required=True)
    p.add_argument("--parallel",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    merge(a.wulfila,a.parallel,a.output)
