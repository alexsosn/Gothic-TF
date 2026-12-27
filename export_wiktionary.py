"""Export independently licensed English Wiktionary Gothic lexical entries."""
import argparse, hashlib, json, unicodedata
from collections import defaultdict
from pathlib import Path
from bhsa_profile import gothic

def norm(s):
    return unicodedata.normalize("NFC",gothic(s)).casefold()

def export(source, output):
    entries=defaultdict(list)
    relations=defaultdict(list)
    with source.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():continue
            r=json.loads(line)
            if r.get("lang_code")!="got" or not r.get("word"):continue
            senses=[]
            for s in r.get("senses",[]):
                for kind in ("form_of","alt_of"):
                    for target in s.get(kind,[]):
                        if target.get("word"):
                            edge=dict(source=r["word"],target=target["word"],key=norm(target["word"]),kind=kind,pos=r.get("pos"),tags=s.get("tags",[]),glosses=s.get("glosses",[]))
                            if edge not in relations[norm(r["word"])]:relations[norm(r["word"])].append(edge)
                if s.get("form_of") or s.get("alt_of") or set(s.get("tags",[])) & {"form-of","alt-of","no-gloss"}:continue
                if s.get("glosses"):
                    senses.append({k:s[k] for k in ("glosses","tags","topics","raw_glosses") if k in s})
            if not senses:continue
            entry={k:r[k] for k in ("word","pos","etymology_number","etymology_text","forms","related","descendants") if k in r}
            entry["senses"]=senses
            key=norm(r["word"])
            entries[key].append(entry)
    assert len(entries)>500, len(entries)
    assert any("word" in g.lower() for e in entries[norm("waurd")] for s in e["senses"] for g in s["glosses"])
    payload=dict(source="https://kaikki.org/dictionary/Gothic/", attribution="English Wiktionary contributors; extracted by Wiktextract / Kaikki.org",license="CC-BY-SA-4.0",license_url="https://creativecommons.org/licenses/by-sa/4.0/",sha256=hashlib.sha256(source.read_bytes()).hexdigest(),method="Lexical senses and separately indexed explicit form-of / alt-of relations; distinct entries retained",entries=entries,relations=relations)
    output.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    compact={key:[{k:e[k] for k in ("word","pos","etymology_number","senses") if k in e} for e in rows] for key,rows in entries.items()}
    for rows in compact.values():
        for e in rows:
            e["senses"]=[{"glosses":s["glosses"]} for s in e["senses"]]
    short=output.with_name("wiktionary-glosses.json")
    short.write_text(json.dumps(dict(payload,entries=compact,relations={}),ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    relation_path=output.with_name("wiktionary-forms.json")
    relation_path.write_text(json.dumps({k:v for k,v in payload.items() if k!="entries"},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("Wiktionary form relations:",len(relations),"source forms;",sum(map(len,relations.values())),"edges;",relation_path.stat().st_size,"bytes")
    def reachable(key):
        seen={key}
        todo=[key]
        while todo:
            k=todo.pop()
            if k in entries:return True
            for edge in relations.get(k,[]):
                target=edge["key"]
                if target not in seen:
                    seen.add(target)
                    todo.append(target)
        return False
    print("Compact English gloss index bytes:",short.stat().st_size)
    # Audit coverage by source, not by total dictionary size.
    import xml.etree.ElementTree as ET
    lemmas=ET.parse(output.parent/"wulfila-source/lemmas.xml").getroot()
    heads=[" ".join("".join(c.itertext()).strip() for c in n if c.tag.rsplit("}",1)[-1]=="form") for n in lemmas if n.tag.rsplit("}",1)[-1]=="lemma"]
    corpus=json.loads((output.parent/"corpus.json").read_text(encoding="utf-8"))
    tokens=[t for s in corpus for t in s["tokens"] if t.get("lemma")]
    ud_keys={t["lemma"] for t in tokens}
    coverage={"wulfila":{"matched":sum(norm(h) in entries for h in heads),"total":len(heads)},"ud_lemmas":{"matched":sum(norm(h) in entries for h in ud_keys),"total":len(ud_keys)},"ud_tokens":{"matched":sum(norm(t["lemma"]) in entries for t in tokens),"total":len(tokens)}}
    coverage["ud_tokens"]["with_relations"]=sum(reachable(norm(t["lemma"])) or reachable(norm(t["word"])) for t in tokens)
    coverage["wulfila"]["with_relations"]=sum(reachable(norm(h)) for h in heads)
    coverage["ud_lemmas"]["with_relations"]=sum(reachable(norm(h)) for h in ud_keys)
    from collections import Counter
    missing=Counter((t["lemma"],t.get("upos","")) for t in tokens if not (reachable(norm(t["lemma"])) or reachable(norm(t["word"]))))
    missing_rows=[dict(lemma=lemma,pos=pos,count=count) for (lemma,pos),count in sorted(missing.items(),key=lambda x:(-x[1],x[0]))]
    assert sum(r["count"] for r in missing_rows)==len(tokens)-coverage["ud_tokens"]["with_relations"]
    output.with_name("wiktionary-missing.json").write_text(json.dumps(missing_rows,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Most frequent uncovered lemma/POS:",json.dumps(missing_rows[:20],ensure_ascii=False))
    print("English spelling coverage:",json.dumps(coverage))
    output.with_name("wiktionary-coverage.json").write_text(json.dumps(coverage,indent=2),encoding="utf-8")
    print("Wiktionary lexical headwords:",len(entries),"entries:",sum(map(len,entries.values())),"bytes:",output.stat().st_size)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("--output",type=Path,default=Path("site/wiktionary-gothic.json"))
    a=p.parse_args()
    export(a.source,a.output)
