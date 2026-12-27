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
    (out / "corpus.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

if __name__ == "__main__":
    main()
