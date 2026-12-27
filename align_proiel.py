"""Map original PROIEL surface tokens onto UD word slots without guessing."""
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET
from tf.fabric import Fabric
from inspect_proiel import URL
from convert_ud import download

def align_sentence(tokens, words, form):
    """Return original token ID -> tuple of UD slots, or reject mismatch."""
    result = {}
    i = 0
    for token in tokens:
        parts = token.attrib["form"].split(" ")
        if i + len(parts) > len(words):
            raise ValueError("UD sentence ended early")
        slots = tuple(words[i:i+len(parts)])
        if [form(w) for w in slots] != parts:
            raise ValueError((token.attrib["id"], parts, [form(w) for w in slots]))
        result[token.attrib["id"]] = slots
        i += len(parts)
    if i != len(words):
        raise ValueError("UD sentence has trailing words")
    return result

def correspondence(root, api):
    F, L = api.F, api.L
    source = {s.attrib["id"]: s for s in root.iter("sentence")}
    mapped = {}
    counts = Counter()
    seen = set()
    for sentence in F.otype.s("sentence"):
        sid = F.sent_id.v(sentence)
        assert sid not in seen and sid in source, sid
        seen.add(sid)
        words = L.d(sentence, otype="word")
        tokens = [t for t in source[sid].findall("token") if "form" in t.attrib]
        local = align_sentence(tokens, words, F.word.v)
        assert not mapped.keys() & local.keys()
        mapped.update(local)
        counts["sentences"] += 1
        counts["split_tokens"] += sum(len(v)>1 for v in local.values())
    counts["ud_slots"] = sum(map(len, mapped.values()))
    counts["source_tokens"] = len(mapped)
    counts["xml_only_sentences"] = len(source.keys()-seen)
    assert counts["ud_slots"] == 55336
    assert len({w for slots in mapped.values() for w in slots}) == 55336
    assert counts["sentences"] == 5401
    assert counts["split_tokens"] == 3
    assert counts["xml_only_sentences"] == 56
    print("PROIEL correspondence:", dict(counts))
    return mapped

def main():
    path = Path("sources/proiel/gothic-nt.xml")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        download(URL, path)
    api = Fabric(locations="tf/ud-1.0").load("sent_id word")
    if not api:
        raise RuntimeError("TF load failed")
    correspondence(ET.parse(path).getroot(), api)

if __name__ == "__main__":
    main()
