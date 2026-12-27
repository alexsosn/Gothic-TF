"""Export independently licensed English Wiktionary Gothic lexical entries."""
import argparse, hashlib, json, unicodedata
from collections import defaultdict
from pathlib import Path
from bhsa_profile import gothic

def norm(s):
    return unicodedata.normalize("NFC",gothic(s)).casefold()

def export(source, output):
    entries=defaultdict(list)
    with source.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():continue
            r=json.loads(line)
            if r.get("lang_code")!="got" or not r.get("word"):continue
            senses=[]
            for s in r.get("senses",[]):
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
    payload=dict(source="https://kaikki.org/dictionary/Gothic/", attribution="English Wiktionary contributors; extracted by Wiktextract / Kaikki.org",license="CC-BY-SA-4.0",license_url="https://creativecommons.org/licenses/by-sa/4.0/",sha256=hashlib.sha256(source.read_bytes()).hexdigest(),method="Gothic lexical senses only; form-of and alt-of senses excluded; normalized spelling index, distinct entries retained",entries=entries)
    output.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    compact={key:[{k:e[k] for k in ("word","pos","etymology_number","senses") if k in e} for e in rows] for key,rows in entries.items()}
    for rows in compact.values():
        for e in rows:
            e["senses"]=[{"glosses":s["glosses"]} for s in e["senses"]]
    short=output.with_name("wiktionary-glosses.json")
    short.write_text(json.dumps(dict(payload,entries=compact),ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("Compact English gloss index bytes:",short.stat().st_size)
    # Audit coverage by source, not by total dictionary size.
    import xml.etree.ElementTree as ET
    lemmas=ET.parse(output.parent/"wulfila-source/lemmas.xml").getroot()
    heads=[" ".join("".join(c.itertext()).strip() for c in n if c.tag.rsplit("}",1)[-1]=="form") for n in lemmas if n.tag.rsplit("}",1)[-1]=="lemma"]
    corpus=json.loads((output.parent/"corpus.json").read_text(encoding="utf-8"))
    tokens=[t for s in corpus for t in s["tokens"] if t.get("lemma")]
    ud_keys={t["lemma"] for t in tokens}
    coverage={"wulfila":{"matched":sum(norm(h) in entries for h in heads),"total":len(heads)},"ud_lemmas":{"matched":sum(norm(h) in entries for h in ud_keys),"total":len(ud_keys)},"ud_tokens":{"matched":sum(norm(t["lemma"]) in entries for t in tokens),"total":len(tokens)}}
    print("English spelling coverage:",json.dumps(coverage))
    output.with_name("wiktionary-coverage.json").write_text(json.dumps(coverage,indent=2),encoding="utf-8")
    print("Wiktionary lexical headwords:",len(entries),"entries:",sum(map(len,entries.values())),"bytes:",output.stat().st_size)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("--output",type=Path,default=Path("site/wiktionary-gothic.json"))
    a=p.parse_args()
    export(a.source,a.output)
