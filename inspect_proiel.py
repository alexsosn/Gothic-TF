"""Audit the pinned original PROIEL XML against the published UD TF corpus."""
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET
from tf.fabric import Fabric
from convert_ud import download

REV = "8e388967a1335ed12335ddc655fe46993ee7d57a"
URL = f"https://raw.githubusercontent.com/proiel/proiel-treebank/{REV}/gothic-nt.xml"

def audit():
    path = Path("sources/proiel/gothic-nt.xml")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        download(URL, path)
    root = ET.parse(path).getroot()
    tf = Fabric(locations="tf/ud-1.0")
    api = tf.load("sent_id word ref")
    if not api:
        raise RuntimeError("TF load failed")
    F, L = api.F, api.L
    source = {}
    counts = Counter()
    attributes = Counter()
    for sentence in root.iter("sentence"):
        sid = sentence.attrib["id"]
        assert sid not in source, sid
        tokens = list(sentence.findall("token"))
        source[sid] = [t for t in tokens if "form" in t.attrib]
        for t in tokens:
            counts["xml_tokens"] += 1
            counts["empty_tokens"] += "empty-token-sort" in t.attrib
            counts["surface_tokens"] += "form" in t.attrib
            counts["secondary_edges"] += len(t.findall("slash"))
            attributes.update(t.attrib.keys())
    seen = set()
    for s in F.otype.s("sentence"):
        sid = F.sent_id.v(s)
        seen.add(sid)
        words = L.d(s, otype="word")
        tokens = source.get(sid)
        if tokens is None:
            counts["missing_sentence"] += 1
            continue
        xml_forms = [t.attrib["form"] for t in tokens]
        ud_forms = [F.word.v(w) for w in words]
        if xml_forms != ud_forms:
            counts["form_mismatch"] += 1
            if counts["form_mismatch"] <= 10:
                print("Mismatch", sid, xml_forms, ud_forms)
            continue
        counts["matched_sentences"] += 1
        counts["matched_words"] += len(words)
    counts["xml_only_sentences"] = len(set(source) - seen)
    print("Counts:", dict(counts))
    print("Token attributes:", dict(attributes))
    print("XML license:", root.findtext("source/license"))
    return counts

if __name__ == "__main__":
    audit()
