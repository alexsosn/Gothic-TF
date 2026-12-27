# Gothic-TF feature reference

The canonical data are native Text-Fabric features. UD Gothic-PROIEL is the source of the first dataset; BHSA-inspired aliases are derived annotations, not independent linguistic analyses.

| Feature | Meaning |
|---|---|
| word, g_word | Original UD token form |
| g_word_utf8 | Generated Gothic Unicode rendering, not diplomatic manuscript transcription |
| after, trailer, trailer_utf8 | Inferred spacing from CoNLL-U MISC |
| lemma, lex | Original UD lemma |
| lex_utf8 | Generated Gothic rendering of lemma |
| upos, xpos | Original UD and PROIEL POS tags |
| sp | Conservative BHSA-inspired POS mapping; absent for unresolved categories |
| gn, nu, ps | Normalized gender, number and person |
| vt | Gothic tense values pres/past, not Hebrew verbal conjugations |
| morph_* | Original individual UD morphological features |
| feats, misc | Original CoNLL-U fields |
| ref | Original Wulfila reference, including Incipit/Explicit |
| dependency | Labeled edge from dependent to head |
| head_id, deprel | Original sentence-local head ID and relation |
| sent_id, parallel_id | Source sentence and parallel identifiers |
| freq_lex | Frequency of the lemma + UPOS group |
| language, languageISO | Gothic, got |

Node types: word (slot), verse, chapter, book, sentence, lex. Lex nodes group lemma + UPOS and link to occurrences through oslots; homonymy within such a group is unresolved. Nodes of each type occupy a contiguous ID interval. Chapters 0 and 999 represent incipit and explicit respectively; original reference strings remain authoritative.

No clause or phrase annotation is inferred from the UD dependencies. Original PROIEL XML and Wulfila TEI are future source layers.

Data: CC BY-NC-SA 3.0. Code: MIT.
