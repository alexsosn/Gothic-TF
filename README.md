# Gothic-TF

[![DOI](https://zenodo.org/badge/1513228478.svg)](https://zenodo.org/badge/latestdoi/1513228478)

Gothic linguistic corpora in [Text-Fabric](https://github.com/annotation/text-fabric).

## Status

The UD conversion and token-level validation have passed CI, including the BHSA-inspired profile. Native PROIEL XML and Project Wulfila TEI converters pass independent conversion and reload CI; the combined research graph remains local. The standalone UD corpus release is independent of the web interface. See [releases](https://github.com/alexsosn/Gothic-TF/releases).

## Build locally

```sh
python -m pip install -r requirements.txt
python convert_ud.py
```

The converter downloads the three UD Gothic-PROIEL splits from pinned commit `c51bc78b73ecea95bd4569a904544ce660636446` into `sources/ud` and writes native TF features to `tf/ud-1.0`. Use a clean source directory to reproduce the pinned build.

```python
from tf.fabric import Fabric
TF = Fabric(locations="tf/ud-1.0")
api = TF.load("word lemma upos dependency")
F, E = api.F, api.E
```

## Additional source-native graphs (local)

```sh
python convert_proiel.py --output local/proiel-1.0
python convert_wulfila.py --output local/wulfila --proiel sources/proiel/gothic-nt.xml --facsimile
```

PROIEL preserves 57,211 source tokens, including empty tokens, and 55,336 UD correspondence nodes. Wulfila preserves 67,404 word nodes, 3,655 lexemes and 3,801 apparatus entries. Both are validated by [native source graph CI](https://github.com/alexsosn/Gothic-TF/actions/workflows/native-source-graphs.yml). See [data rights](docs/data-license.md) before redistribution.

## Text-Fabric browser

Clone the repository (the validated TF dataset is included), then run `text-fabric alexsosn/Gothic-TF:clone` from a conventional Text-Fabric clone location (`~/github/alexsosn/Gothic-TF`). The app configuration is in `app/config.yaml`. The native dataset is published in [`tf/ud-1.0`](tf/ud-1.0).

See the [feature reference](docs/features.md) for BHSA-compatible aliases, original annotations and limitations.

## Static web browser

The [public corpus browser](https://alexsosn.github.io/Gothic-TF/) is deployed by GitHub Actions after data and Chromium checks. The parallel reader groups words by canonical verse, with interactive alignment in both directions. The browser includes separately attributed Wulfila source snapshots, lexical candidates, manuscript evidence, and independently licensed Greek data. See [sources, methods and licenses](https://alexsosn.github.io/Gothic-TF/sources.html). Chromium and Firefox tests verify the book-local reader, dictionary concordances and manuscript indices.

For local development, run `python export_web.py` followed by `python -m http.server 8000 --directory site`, then open http://localhost:8000/.

## Model

Word slots; book, chapter, verse and sentence nodes. Original CoNLL-U token attributes and individual morphological features (`morph_Case`, etc.). Labeled dependency edges point from dependent to head; root tokens have no outgoing basic dependency edge. Sentence IDs, dataset splits, source references and parallel IDs are retained. The parallel ID is a sentence reference, not a word alignment. Text display uses source transliteration and inferred spacing.

## Sources and licenses

- [UD Gothic-PROIEL](https://github.com/UniversalDependencies/UD_Gothic-PROIEL): CC BY-NC-SA 3.0; converted from [PROIEL](https://github.com/proiel/proiel-treebank), with text and tokenization from [Project Wulfila](https://www.wulfila.be/).
- Dag T. T. Haug and Marius L. Jøhndal (2008), *Creating a Parallel Treebank of the Old Indo-European Bible Translations*, LaTeCH 2008, pp. 27–34.

MIT applies to conversion software only. Derived UD corpus data remain CC BY-NC-SA 3.0. Cite the upstream corpus as well as this software (see [CITATION.cff](CITATION.cff)). The Zenodo badge resolves to a DOI after the first archived release.
