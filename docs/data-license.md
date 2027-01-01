# Gothic-TF dataset license

Derived from [UD Gothic-PROIEL](https://github.com/UniversalDependencies/UD_Gothic-PROIEL/tree/c51bc78b73ecea95bd4569a904544ce660636446), converted by Dag Haug from PROIEL, using text and tokenization from Project Wulfila.

Upstream metadata specify CC BY-NC-SA 3.0 Generic. The upstream LICENSE.txt also names 3.0 but links to 4.0; this inconsistency should be clarified with the maintainers. Pending clarification, preserve the declared [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/) terms and do not claim a more permissive license.

Changes: conversion to Text-Fabric, BHSA-inspired derived aliases, inferred spacing and Unicode rendering, lemma/POS grouping. Cite the upstream dataset and Haug & Jøhndal (2008), Creating a Parallel Treebank of the Old Indo-European Bible Translations, LaTeCH, 27–34, as well as Gothic-TF. MIT covers conversion code only.


## Publication boundaries (2026-12-27)

- UD: existing standalone public dataset; retain upstream attribution and declared NC-SA 3.0.
- PROIEL XML: [release history](https://github.com/proiel/proiel-treebank/releases) documents migration to CC BY-NC-SA 4.0; pinned XML is authoritative. Keep separately attributed source layers.
- Wulfila: [copyright statement](https://wulfila.be/project/copyright/) distinguishes public-domain historical works from modern project contributions permitted for noncommercial use with attribution. Keep transformed modern annotations local pending clarification of redistribution and adaptation terms.
- MorphGNT: [README](https://github.com/morphgnt/sblgnt/blob/master/README.md) specifies CC BY-SA 3.0 for annotations and separate terms for the text. [Faithlife license](https://github.com/Faithlife/SBLGNT/blob/master/LICENSE) must be evaluated for the pinned revision. Do not assume compatibility of BY-SA and BY-NC-SA for adaptations.
- Facsimile: external hyperlinks only, no copied images or thumbnails until item-specific rights are checked.
- The combined research graph remains local. Public Pages v1 uses only the existing UD export and external resource links. Separate licenses and attribution for independently distributable layers; no blanket MIT license for data.
- No newly generated merged graph, Greek corpus or Wulfila annotation export is uploaded to Pages, releases or Zenodo pending review. This is a conservative publication policy, not a legal determination.


## Follow-up rights review: Greek text and facsimiles (2026-12-27)

This supersedes the earlier blanket hold on standalone Greek publication.
- SBLGNT v1.1 (2022-12-19) is CC BY 4.0, confirmed by https://www.sblgnt.com/license/ and https://github.com/Faithlife/SBLGNT . Credit Michael W. Holmes (editor), Society of Biblical Literature and Logos Bible Software (copyright 2010), identify conversion changes, link source and license. Historical EULA restrictions are not the current license.
- MorphGNT parsing and lemmatization are CC BY-SA 3.0, as stated at https://github.com/morphgnt/sblgnt . The standalone Greek TF adaptation can be published with appropriate attribution and compatible ShareAlike licensing, retaining CC BY 4.0 attribution for the underlying text. Verify exact pinned source notices before packaging.
- Do not impose NC on the independent Greek layer. Keep independently licensed exports separate from NC-SA Gothic layers; a single browser may display them together. A genuinely inseparable combined adaptation still needs a compatibility review.
- The 1927 facsimile, Alvin record 173610, is reported as Public Domain Mark 1.0 by Project Wulfila's 2026 source note: https://wulfila.be/gothic/manuscripts/Codex_Argenteus_table.pdf . Prefer the library's own images and retain bibliographic attribution. This does not independently establish rights in Landau's 1998 digitization.
- Alvin record 60279 (original manuscript): direct record access blocked during review. At least one image is labeled CC0 on https://commons.wikimedia.org/wiki/File:Codex_Argenteus_page.jpg ; verify record-level rights before bulk redistribution. Alvin metadata are CC0 and its IIIF service supports reuse: https://www.alvin-portal.org/info/en/copyright.html and https://cora.alvin-portal.org/alvin/en/api/iiif .
- Publication recommendation: independent Greek and Gothic data packages with per-source notices; IIIF or external facsimile delivery after rights verification. No change to Wulfila modern annotation publication hold or monolithic merged-graph hold.

## Source-native release review

Both source-native graphs passed independent conversion, reload and inventory CI: https://github.com/alexsosn/Gothic-TF/actions/runs/52170121250 .

- PROIEL: https://github.com/proiel/proiel-treebank/releases and https://github.com/proiel/dev.syntacticus.org/blob/master/docs/proiel.md document CC BY-NC-SA 4.0. Prepare an independently attributed PROIEL release. Preserve pinned XML attribution and document TF conversion changes; review the derived UD correspondence features separately.
- Wulfila: https://wulfila.be/gothic/text/header/ explicitly permits noncommercial distribution of copies with source description and project reference. https://wulfila.be/project/copyright/ permits noncommercial use of modern annotations with attribution. This supports original source snapshots; redistribution of transformed modern annotations deserves explicit clarification. Do not assign a CC license to those annotations ourselves.
- Pages currently serves independently attributed source XML and derived browser indices; earlier statements describing Pages as UD-only are historical and no longer describe the deployed site. The monolithic research graph remains local.

## Wulfila source-native packaging policy

Prepare a standalone source-preserving TF package under the original Project Wulfila noncommercial-use and attribution conditions, without relicensing the scientific annotations. The conversion changes the technical representation, not the source readings or analyses. Retain the original source URLs, snapshot hashes, copyright notices, TEI header and bibliographic credits. Keep derived normalization and cross-corpus bridges separate from the source-native release. The project's consent to distribution of the converted representation has not been independently confirmed; document that distinction and do not claim endorsement. The mixed-license research graph remains a separate local build.

## Unified distribution from v1.1.0

One tagged Gothic-TF distribution contains all three Gothic editions. Earlier packaging notes describe the separate prototypes. UD retains CC BY-NC-SA 3.0, PROIEL retains CC BY-NC-SA 4.0, and the unchanged Wulfila source conversion retains its original terms, notices and XML. See editions/tf/proiel/LICENSE.md and editions/tf/wulfila/RIGHTS.md. These notices apply independently. Greek datasets, facsimile images and the mixed research graph are excluded.
