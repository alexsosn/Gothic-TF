"""Local-only alignment of Gothic PROIEL to a user-built unified SBLGNT.

External identifiers are not TF edges. Optional local TSV is an interchange
report with exact target feature hashes, not a canonical TF annotation layer.
"""
import argparse
import hashlib
import csv
from collections import Counter, defaultdict
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from tf.fabric import Fabric
from inspect_proiel import REV, URL
from convert_ud import download
from align_greek import candidates, lemma_gap_candidates

GREEK_URL = f"https://raw.githubusercontent.com/proiel/proiel-treebank/{REV}/greek-nt.xml"
BOOKS = dict(zip(
    "MATT MARK LUKE JOHN ACTS ROM 1COR 2COR GAL EPH PHIL COL 1THESS 2THESS 1TIM 2TIM TIT PHLM HEB JAS 1PET 2PET 1JOHN 2JOHN 3JOHN JUDE REV".split(),
    ["Matthew","Mark","Luke","John","Acts","Romans","1_Corinthians","2_Corinthians","Galatians","Ephesians","Philippians","Colossians","1_Thessalonians","2_Thessalonians","1_Timothy","2_Timothy","Titus","Philemon","Hebrews","James","1_Peter","2_Peter","1_John","2_John","3_John","Jude","Revelation"]))

def reference(value):
    m = re.fullmatch(r"([A-Z0-9]+) (\d+)\.(\d+)", value or "")
    if not m or m[1] not in BOOKS:
        return None
    return BOOKS[m[1]], int(m[2]), int(m[3])

def sources(directory):
    directory.mkdir(parents=True, exist_ok=True)
    roots = []
    for name,url in [("gothic-nt.xml",URL),("greek-nt.xml",GREEK_URL)]:
        path = directory/name
        if not path.exists():
            download(url,path)
        roots.append(ET.parse(path).getroot())
    return roots

def source_links(gothic, greek):
    target = {}
    for t in greek.iter("token"):
        key = t.attrib["id"]
        assert key not in target, key
        target[key] = t
    links = []
    counts = Counter()
    for t in gothic.iter("token"):
        key = t.get("alignment-id")
        if not key:
            continue
        counts["alignment_attributes"] += 1
        g = target.get(key)
        if g is None:
            counts["unresolved_target"] += 1
            continue
        counts["resolved_target"] += 1
        counts["target_empty"] += "form" not in g.attrib
        counts["same_reference"] += t.get("citation-part") == g.get("citation-part")
        links.append((t,g))
    assert counts['alignment_attributes'] == counts['resolved_target'] == counts['same_reference'] == 48371
    assert not counts['target_empty']
    print("PROIEL link audit:",dict(counts))
    return links

def align(gothic, greek, directory, output=None, lemma_recovery=False):
    api = Fabric(locations=str(directory)).load("book chapter verse morph_word_form morph_lemma")
    if not api or api.F.otype.slotType != "unit" or "morph_word" not in api.F.otype.all:
        raise ValueError("Expected locally built unified SBLGNT")
    greek_verses = defaultdict(list)
    for t in greek.iter("token"):
        ref = reference(t.get("citation-part"))
        if ref and "form" in t.attrib:
            greek_verses[ref].append(t)
    greek_map = defaultdict(list)
    counts = Counter()
    covered_refs = set()
    for verse in api.F.otype.s("verse"):
        ref = api.T.sectionFromNode(verse)
        tokens = greek_verses.get(ref,[])
        words = api.L.d(verse,otype="morph_word")
        if not tokens or not words:
            continue
        covered_refs.add(ref)
        counts["shared_verses"] += 1
        counts["tischendorf_tokens_in_shared_verses"] += len(tokens)
        counts["sblgnt_tokens_in_shared_verses"] += len(words)
        left = [t.get("form") for t in tokens]
        right = [api.F.morph_word_form.v(w) for w in words]
        matches = candidates(left,right)
        if lemma_recovery:
            matches.update(lemma_gap_candidates(left,right,[t.get("lemma") for t in tokens],
                           [api.F.morph_lemma.v(w) for w in words],matches))
        for (i,j),status in matches.items():
            greek_map[tokens[i].get("id")].append((words[j],status))
            counts[status] += 1
    counts["greek_verses_without_morphgnt"] = len(set(greek_verses) - covered_refs)
    counts["tischendorf_tokens_with_candidates"] = len(greek_map)
    rows = []
    for g,t in source_links(gothic,greek):
        matches = greek_map.get(t.get("id"),[])
        for node, status in matches:
            rows.append((g.get("id"), t.get("id"), node, status))
        counts["gothic_tokens_with_candidate"] += bool(matches)
        counts["gothic_tokens_without_candidate"] += not matches
        counts["gothic_tokens_with_mandatory_candidate"] += any(status == "mandatory_lcs" for _, status in matches)
        counts["gothic_tokens_with_lemma_candidate"] += any(status == "unique_lemma_gap" for _, status in matches)
        counts["gothic_tokens_with_only_ambiguous_candidates"] += bool(matches) and all(status == "ambiguous_lcs" for _, status in matches)
    print("Cross-edition candidate audit:",dict(counts),flush=True)
    print("Unmatched Greek references by book:",dict(Counter(ref[0] for ref in set(greek_verses)-covered_refs)),flush=True)
    assert counts["shared_verses"] > 7000, "Unexpectedly low verse correspondence"
    assert counts["gothic_tokens_with_candidate"] > 40000, "Unexpectedly low Gothic coverage"
    if output:
        output.mkdir(parents=True, exist_ok=True)
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(directory.glob("*.tf")) if p.is_file()}
        with (output / "target-sha256.txt").open("w", encoding="utf-8") as stream:
            for name, digest in hashes.items():
                stream.write(f"{digest}  {name}\n")
        with (output / "alignment.tsv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(("gothic_proiel_id", "greek_proiel_id", "sblgnt_node", "candidate_status"))
            writer.writerows(sorted(rows))
        assert rows, "No cross-edition candidates"
    return greek_map

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=Path("sources/proiel"))
    parser.add_argument("--sblgnt",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--lemma-recovery",action="store_true")
    args = parser.parse_args()
    gothic,greek = sources(args.source)
    if args.sblgnt:
        align(gothic,greek,args.sblgnt,args.output,args.lemma_recovery)
    else:
        source_links(gothic,greek)

if __name__ == "__main__":
    main()
