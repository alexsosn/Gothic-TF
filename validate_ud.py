"""Verify the exported TF dataset against every source token."""
from pathlib import Path
from tf.fabric import Fabric
from convert_ud import sentences, reference
from bhsa_profile import gothic, POS, MORPH
from collections import Counter

def validate(source=Path("sources/ud"), output=Path("tf/ud-1.0")):
    tf = Fabric(locations=str(output))
    api = tf.loadAll()
    if not api:
        raise RuntimeError("Cannot load TF dataset")
    F, E, L, T = api.F, api.E, api.L, api.T
    originals = {}
    for split in ("train", "dev", "test"):
        for meta, rows in sentences(source / f"got_proiel-ud-{split}.conllu"):
            key = meta["sent_id"]
            assert key not in originals, key
            originals[key] = (split, meta, rows)
    seen, seen_words = set(), set()
    frequencies = Counter((r[2], r[3]) for _, _, rows in originals.values() for r in rows if r[2] != "_")
    for sentence in F.otype.s("sentence"):
        sid = F.sent_id.v(sentence)
        assert sid not in seen, sid
        seen.add(sid)
        split, meta, rows = originals[sid]
        assert F.split.v(sentence) == split, sid
        for field, attr in (("source", "source"), ("text", "sentence_text"), ("parallel_id", "parallel_id")):
            assert (api.Fs(attr).v(sentence) or "") == meta.get(field, ""), (sid, attr)
        words = L.d(sentence, otype="word")
        assert len(words) == len(rows), sid
        ids = {row[0]: word for word, row in zip(words, rows)}
        roots = 0
        for word, row in zip(words, rows):
            assert word not in seen_words, word
            seen_words.add(word)
            for attr, expected in zip(("token_id", "word", "lemma", "upos", "xpos", "feats", "head_id", "deprel", "enhanced_deps", "misc"), row):
                feature = api.Fs(attr) if attr in tf.features else None
                actual = feature.v(word) if feature else None
                assert actual == (None if expected == "_" else expected), (sid, row[0], attr, actual, expected)
            for item in row[5].split("|"):
                if "=" in item:
                    attr, value = item.split("=", 1)
                    assert api.Fs("morph_" + attr).v(word) == value, (sid, attr)
            assert F.g_word.v(word) == row[1], (sid, "g_word")
            assert F.g_word_utf8.v(word) == gothic(row[1]), (sid, "g_word_utf8")
            assert F.languageISO.v(word) == "got", sid
            assert F.sp.v(word) == POS.get(row[3]), (sid, "sp")
            for original, (alias, mapping) in MORPH.items():
                values = dict(item.split("=", 1) for item in row[5].split("|") if "=" in item)
                assert api.Fs(alias).v(word) == mapping.get(values.get(original)), (sid, alias)
            if row[2] != "_":
                assert F.lex.v(word) == row[2], (sid, "lex")
                assert F.freq_lex.v(word) == frequencies[row[2], row[3]], (sid, "freq_lex")
            assert T.sectionFromNode(word) == reference(row), (sid, row[0], T.sectionFromNode(word), reference(row))
            expected = {} if row[6] == "0" else {ids[row[6]]: row[7]}
            assert dict(E.dependency.f(word)) == expected, (sid, row[0])
            roots += row[6] == "0"
            visited = set()
            current = row[0]
            heads = {r[0]: r[6] for r in rows}
            while current != "0":
                assert current not in visited, (sid, "cycle")
                visited.add(current)
                current = heads[current]
        assert roots == 1, (sid, roots)
    assert seen == set(originals)
    assert seen_words == set(F.otype.s("word"))
    assert len(seen_words) == 55336
    lexical_groups = {}
    for node in F.otype.s("lex"):
        key = (F.lex.v(node), F.upos.v(node))
        assert key not in lexical_groups, key
        slots = L.d(node, otype="word")
        lexical_groups[key] = len(slots)
        assert all((F.lemma.v(w), F.upos.v(w)) == key for w in slots), key
        assert F.freq_lex.v(node) == len(slots), key
    assert lexical_groups == frequencies
    assert api.S.search("word sp=verb")
    results = api.S.search("word upos=VERB")
    assert results, "TF search returned no verbs"
    print(f"Verified {len(seen_words)} tokens, {len(seen)} sentences and TF search")

if __name__ == "__main__":
    validate()
