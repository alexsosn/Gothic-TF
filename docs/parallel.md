# Local Gothic–Greek parallel graph

Build the unified SBLGNT corpus using the pinned instructions in
[alexsosn/sblgnt](https://github.com/alexsosn/sblgnt), then run:

```sh
python build_parallel.py --sblgnt /tmp/sblgnt-unified --output local/parallel
```

The output is a research projection, not a complete replacement for either
parent dataset. Its unit slots represent independent source occurrences.
The shared book/chapter/verse hierarchy denotes reference co-occurrence.
Original PROIEL alignment edges and computed cross-edition edges remain
separate. No cross-edition candidate is a manually verified alignment.

```python
from tf.fabric import Fabric
api = Fabric(locations="local/parallel").load(
    "got_lemma got_part_of_speech morph_lemma morph_tense "
    "proiel_alignment edition_alignment"
)
results = api.S.search("""
gothic_token got_part_of_speech=V-
-proiel_alignment> tischendorf_token
-edition_alignment=mandatory_lcs> sblgnt_word morph_tense
""", limit=20)
```

The full-source audit measured 48,371 original Gothic-to-Greek links,
all resolvable. Of these, 47,178 have a mandatory LCS candidate, 108
only ambiguous candidates, and 1,085 no candidate. Mandatory means
present in every optimal exact-normalized-form LCS, not philological
certainty. Repeated forms, variants, word-order changes, and verse
numbering differences can affect this result.

The graph contains Greek source data and must be generated locally;
do not commit it or upload it as a public artifact. The SBLGNT parent
graph fingerprint identifies the exact input features.
