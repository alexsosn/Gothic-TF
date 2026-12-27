"""BHSA-inspired aliases; original UD annotations remain authoritative."""
from collections import defaultdict

# Only map categories with defensible correspondence.
POS = {"VERB":"verb", "NOUN":"subs", "PROPN":"nmpr", "ADJ":"adjv",
       "ADV":"advb", "ADP":"prep", "CCONJ":"conj", "SCONJ":"conj",
       "INTJ":"intj"}
MORPH = {
    "Gender": ("gn", {"Masc":"m", "Fem":"f", "Neut":"n"}),
    "Number": ("nu", {"Sing":"sg", "Plur":"pl", "Dual":"du"}),
    "Person": ("ps", {"1":"p1", "2":"p2", "3":"p3"}),
    "Tense": ("vt", {"Pres":"pres", "Past":"past"}),
}
ALPHABET = dict(zip("abgdeqzþiklmnj", "𐌰𐌱𐌲𐌳𐌴𐌵𐌶𐌸𐌹𐌺𐌻𐌼𐌽𐌾"))
ALPHABET.update(dict(zip("uprst wfxƕo".replace(" ", ""), "𐌿𐍀𐍂𐍃𐍄𐍅𐍆𐍇𐍈𐍉")))

def gothic(text):
    return "".join(ALPHABET.get(ch.lower(), ch) for ch in text)

def normalize(nf, groups, n):
    lexemes = defaultdict(set)
    for word in range(1, n + 1):
        form = nf["word"][word]
        lemma = nf["lemma"].get(word)
        upos = nf["upos"].get(word)
        nf["g_word"][word] = form
        nf["g_word_utf8"][word] = gothic(form)
        nf["trailer"][word] = nf["trailer_utf8"][word] = nf["after"][word]
        nf["language"][word] = "Gothic"
        nf["languageISO"][word] = "got"
        if upos in POS:
            nf["sp"][word] = POS[upos]
        for original, (alias, mapping) in MORPH.items():
            value = nf["morph_" + original].get(word)
            if value in mapping:
                nf[alias][word] = mapping[value]
        if lemma is not None:
            nf["lex"][word] = lemma
            nf["lex_utf8"][word] = gothic(lemma)
            lexemes[lemma, upos or ""].add(word)
    for (lemma, upos), slots in lexemes.items():
        groups["lex", (lemma, upos)].update(slots)
        for word in slots:
            nf["freq_lex"][word] = len(slots)
