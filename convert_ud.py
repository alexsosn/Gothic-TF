"""Convert pinned UD Gothic-PROIEL CoNLL-U into native Text-Fabric features."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import time
import shutil
import http.client
from tf.fabric import Fabric
from bhsa_profile import normalize, gothic, POS

REV = "c51bc78b73ecea95bd4569a904544ce660636446"
BASE = f"https://raw.githubusercontent.com/UniversalDependencies/UD_Gothic-PROIEL/{REV}/"
BOOKS = "MATT MARK LUKE JOHN ROM 1COR 2COR GAL EPH PHIL COL 1THESS 2THESS 1TIM 2TIM TIT PHLM".split()

def sentences(path):
    meta, rows = {}, []
    for line in path.read_text(encoding="utf-8").splitlines() + [""]:
        if not line.strip():
            if rows:
                yield meta, rows
            meta, rows = {}, []
        elif line.startswith("#"):
            key, sep, val = line[1:].strip().partition(" = ")
            if sep:
                meta[key] = val
        else:
            row = line.split("\t")
            if len(row) != 10:
                raise ValueError(f"Invalid CoNLL-U row: {line}")
            if not row[0].isdigit():
                raise ValueError(f"Unsupported non-integer token ID: {row[0]}")
            rows.append(row)

def reference(row):
    misc = dict(x.split("=", 1) for x in row[9].split("|") if "=" in x)
    ref = misc.get("Ref", "")
    match = re.fullmatch(r"(.+?)_(\d+|Incipit|Explicit)\.(\d+)", ref)
    if not match:
        raise ValueError(f"Unrecognized reference: {ref}")
    b, c, v = match.groups()
    return b, {"Incipit": 0, "Explicit": 999}.get(c, int(c) if c.isdigit() else 0), int(v)

def build(paths, output):
    nf, ef = defaultdict(dict), defaultdict(dict)
    groups = defaultdict(set)
    records = []
    for split, path in paths:
        for meta, rows in sentences(path):
            records.append((meta, rows, split))
    # Dataset splits are not canonical text order. Preserve source sentence order
    # within each chapter by the original numeric PROIEL sentence identifier.
    def key(record):
        m, rows, _ = record
        b, c, v = reference(rows[0])
        return (BOOKS.index(b) if b in BOOKS else len(BOOKS), b, c, v, int(m["sent_id"]))
    records.sort(key=key)
    n = 0
    for meta, rows, split in records:
        ids = {}
        for row in rows:
            n += 1
            i, form, lemma, upos, xpos, feats, head, rel, deps, misc = row
            if i in ids:
                raise ValueError("Duplicate token ID")
            ids[i] = n
            b, c, v = reference(row)
            nf["otype"][n] = "word"
            for name, value in zip(("token_id","word","lemma","upos","xpos","feats","head_id","deprel","enhanced_deps","misc"), row):
                if value != "_":
                    nf[name][n] = value
            nf["ref"][n] = dict(x.split("=", 1) for x in misc.split("|") if "=" in x)["Ref"]
            nf["after"][n] = "" if "SpaceAfter=No" in misc.split("|") else " "
            for feature in feats.split("|"):
                if "=" in feature:
                    k, value = feature.split("=", 1)
                    nf["morph_" + k][n] = value
            for typ, k in (("book",(b,)),("chapter",(b,c)),("verse",(b,c,v))):
                groups[typ,k].add(n)
        for row in rows:
            if row[6] != "0":
                ef["dependency"][ids[row[0]]] = {ids[row[6]]:row[7]}
        groups["sentence",(meta["sent_id"],split,meta.get("source",""),meta.get("text",""),meta.get("parallel_id",""))].update(ids.values())
    if not n:
        raise ValueError("No words")
    normalize(nf, groups, n)
    for (typ, k), slots in sorted(groups.items(), key=lambda item:(("verse", "chapter", "book", "sentence", "lex").index(item[0][0]), min(item[1]), item[0][1])):
        n += 1
        nf["otype"][n] = typ
        ef["oslots"][n] = slots
        if typ == "sentence":
            for name, val in zip(("sent_id","split","source","sentence_text","parallel_id"),k):
                nf[name][n] = val
        elif typ == "lex":
            lemma, upos = k
            nf["lex"][n] = lemma
            nf["lex_utf8"][n] = gothic(lemma)
            nf["language"][n] = "Gothic"
            nf["languageISO"][n] = "got"
            nf["freq_lex"][n] = len(slots)
            if upos:
                nf["upos"][n] = upos
            if upos in POS:
                nf["sp"][n] = POS[upos]
        else:
            nf[typ][n] = k[-1]
    md = {"": {"source":BASE,"license":"CC BY-NC-SA 3.0","language":"got"},
          "otext":{"sectionTypes":"book,chapter,verse","sectionFeatures":"book,chapter,verse","fmt:text-orig-full":"{g_word_utf8}{trailer_utf8}","fmt:text-trans-full":"{g_word}{trailer}"},
          "oslots":{"valueType":"int","edgeValues":False},
          "dependency":{"edgeValues":True,"valueType":"str","description":"dependent to head, labeled by UD relation"}}
    for f in nf:
        md[f] = {"valueType":"int" if f in ("chapter","verse","freq_lex") else "str"}
    output.mkdir(parents=True, exist_ok=True)
    tf = Fabric(locations=str(output))
    if not tf.save(nodeFeatures=dict(nf),edgeFeatures=dict(ef),metaData=md):
        raise RuntimeError("TF save failed")
    tf = Fabric(locations=str(output))
    api = tf.load("word lemma upos dependency")
    if not api:
        raise RuntimeError("TF load failed")
    assert len(tuple(api.F.otype.s("word"))) == sum(len(r) for _,r,_ in records)
    for typ in ("book", "chapter", "verse", "sentence", "lex"):
        expected = {node for node, value in nf["otype"].items() if value == typ}
        assert set(api.F.otype.s(typ)) == expected, f"Non-contiguous or invalid {typ} nodes"
    print(f"Validated {len(records)} sentences and {len(tuple(api.F.otype.s('word')))} words")

def download(url, path):
    temporary = path.with_suffix(path.suffix + ".part")
    for attempt in range(6):
        try:
            request = Request(url, headers={"User-Agent": "Gothic-TF"})
            with urlopen(request, timeout=60) as response, temporary.open("wb") as stream:
                shutil.copyfileobj(response, stream)
                expected = response.headers.get("Content-Length")
                if expected is not None and stream.tell() != int(expected):
                    raise OSError("Incomplete download")
            temporary.replace(path)
            return
        except (URLError, OSError, http.client.HTTPException) as exc:
            temporary.unlink(missing_ok=True)
            if attempt == 5 or (isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504)):
                raise
            delay = 2 ** (attempt + 1)
            print(f"Download failed: {exc}; retrying {url} in {delay}s", flush=True)
            time.sleep(delay)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=Path("sources/ud"))
    parser.add_argument("--output",type=Path,default=Path("tf/ud-1.0"))
    args = parser.parse_args()
    args.source.mkdir(parents=True,exist_ok=True)
    paths = []
    for split in ("train","dev","test"):
        name = f"got_proiel-ud-{split}.conllu"
        path = args.source / name
        if not path.exists():
            download(BASE + name, path)
        paths.append((split,path))
    build(paths,args.output)

if __name__ == "__main__":
    main()
