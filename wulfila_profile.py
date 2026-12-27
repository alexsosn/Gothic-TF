"""Conservative source-local morphology for Wulfila."""
TABLES = {
    "gn":{"MASC":"m","FEM":"f","NEUT":"n"},
    "nu":{"SING":"sg","PLUR":"pl","DUAL":"du"},
    "ps":{"1":"p1","2":"p2","3":"p3"},
    "vt":{"PRES":"pres","PRET":"past"},
    "case":{"NOM":"nom","ACC":"acc","DAT":"dat","GEN":"gen","VOC":"voc","INS":"ins"},
    "mood":{"IND":"indicative","OPT":"optative","IMP":"imperative","INF":"infinitive","PART":"participle"},
    "voice":{"ACT":"active","PAS":"passive"},
    "strength":{"STRONG":"strong","WEAK":"weak"},
    "degree":{"CMP":"comparative","SPR":"superlative"},
}
def decode(label):
    parts = label.split("-")
    result = {}
    for feature,table in TABLES.items():
        values = {table[p] for p in parts if p in table}
        if len(values)==1:
            result[feature] = values.pop()
    return result

def consensus(options):
    if not options:
        return {}
    return {k:v for k,v in options[0].items()
            if all(other.get(k)==v for other in options[1:])}

def normalize(api,nf,mapping):
    def children(n,typ):
        return [c for c in api.E.xml_parent.t(n) if api.F.otype.v(c)==typ]
    def label(n):
        names = children(n,"grammar_name")
        assert len(names)==1
        return api.F.xml_text.v(names[0]).strip()
    def put(n,attrs):
        for k,v in attrs.items():
            nf[k][mapping[n]] = v
    definitions = {n:decode(label(n)) for n in api.F.otype.s("grammar_tag")}
    for n,attrs in definitions.items():
        put(n,attrs)
    for word in api.F.otype.s("word"):
        put(word,{"languageISO":"got"})
        options = []
        complex_word = bool(children(word,"tokens_subtokens"))
        for analysis in children(word,"tokens_analysis"):
            for lemma in children(analysis,"tokens_lemma"):
                parses = []
                for tag in children(lemma,"tokens_tag"):
                    targets = api.E.tag_reference.f(tag)
                    attrs = definitions[targets[0]] if len(targets)==1 else {}
                    put(tag,attrs)
                    parses.append(attrs)
                common = consensus(parses)
                put(lemma,common)
                if api.F.attr_subtoken.v(lemma) is not None:
                    complex_word = True
                options.append(common)
        if not complex_word:
            put(word,consensus(options))
