"""Export derived web assets from the canonical TF corpus."""
import json
from pathlib import Path
from tf.fabric import Fabric

def main():
    out = Path("site")
    out.mkdir(exist_ok=True)
    tf = Fabric(locations="tf/ud-1.0")
    api = tf.loadAll()
    if not api:
        raise RuntimeError("TF load failed")
    F, E, L = api.F, api.E, api.L
    fields = [f for f in tf.features if f not in ("otype", "oslots", "otext") and not f.startswith("__") and not tf.features[f].isEdge and not tf.features[f].isConfig]
    data = []
    for s in F.otype.s("sentence"):
        words = L.d(s, otype="word")
        tokens = []
        for w in words:
            token = {f: api.Fs(f).v(w) for f in fields if api.Fs(f).v(w) is not None}
            token["id"] = w
            token["heads"] = [edge[0] if isinstance(edge, (tuple, list)) else edge for edge in E.dependency.f(w)]
            tokens.append(token)
        ids = {t["id"] for t in tokens}
        assert all(len(t["heads"]) <= 1 and all(h in ids for h in t["heads"]) for t in tokens)
        assert sum(not t["heads"] for t in tokens) == 1
        data.append({"id": F.sent_id.v(s), "tokens": tokens})
    assert sum(len(s["tokens"]) for s in data) == 55336
    def write(path, value):
        path.write_text(json.dumps(value,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    write(out/"corpus.json",data)
    from collections import defaultdict
    books=defaultdict(list)
    chapters=defaultdict(set)
    for sentence in data:
        refs=[t["ref"].split("_",1) for t in sentence["tokens"]]
        for book in dict.fromkeys(b for b,_ in refs):
            books[book].append(sentence)
        for book,ref in refs:
            chapters[book].add(ref.split(".",1)[0])
    directory=out/"corpus-books"
    directory.mkdir(exist_ok=True)
    manifest={}
    for book,sentences in books.items():
        path=directory/(book+".json")
        write(path,sentences)
        manifest[book]={"chapters":sorted(chapters[book],key=lambda x:(not x.isdigit(),int(x) if x.isdigit() else x)),
                        "sentences":len(sentences),"bytes":path.stat().st_size,
                        "pos":sorted({t["upos"] for s in sentences for t in s["tokens"] if t.get("upos")}),
                        "features":sorted({k for s in sentences for t in s["tokens"] for k in t if k.startswith("morph_") or k in ("sp","gn","nu","ps","vt")})}
    assert {s["id"] for rows in books.values() for s in rows}=={s["id"] for s in data}
    write(out/"corpus-books.json",manifest)
    print("Book shards:",len(books),"full bytes:",(out/"corpus.json").stat().st_size,"smallest:",min(x["bytes"] for x in manifest.values()))

if __name__ == "__main__":
    main()
