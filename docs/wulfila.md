# Project Wulfila integration

Full source audit: https://github.com/alexsosn/Gothic-TF/actions/runs/52050804081

## Source identity (December 2026 snapshot)

| File | SHA-256 |
|---|---|
| edition.xml | ef5da62f5327d7acc88ccb78f3e8cca25fa242f18c9b5b9aa18791d032e68d86 |
| tokens.xml | cf98ab057e5a4141ee9ca7701da518871f125b6299394db5feaad469263b6e85 |
| lemmas.xml | 5622a69fab420ec533059afcf48236c2073a86797984a7492fe9dfced6feb044 |
| grammar.xml | b244730d4352f3b66416e73095952514c60f3068e5fde8ad48adeaafedc83f0c |
| dictionary.xml | 6cf4b241c4d8fe4ef38eefa0256899e1d085e3fc915288825de27be5ff592986 |

67,404 token IDs and 4,340 segment IDs resolve in TEI. One lemma reference is unresolved. Of 53,549 parseable legacy PROIEL identifiers all resolve to identical segment and witness, and 53,419 match surface form exactly. Preserve the 130 differences; do not overwrite either reading. 3,662 PROIEL tokens lack parseable legacy IDs, including empty tokens.

## Native graph requirements

Use Wulfila token slots independently of UD slots. Preserve segment and book containment, TEI source IDs, morphology alternatives and their grouping, verified flags, subtokens, explicit lemma references, grammar definitions, dictionary senses, witness readings, page breaks and editorial interventions. Do not equate TEI apparatus elements with one another or infer reading scopes from proximity. No serialized XML/JSON features. Record unresolved references explicitly. Avoid fabricating word occurrences for unattested lexemes; use source-native nontextual units if necessary.

The PROIEL bridge must preserve exact-ID correspondence separately from exact-form agreement. Source annotations and variant readings must not be collapsed into a canonical normalized text.

Before public deployment verify individual source licenses and attribution; local conversion is the initial scope. No upstream data are committed by this audit.
