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
    pos_map = {"Noun, proper":"nmpr","Noun, common":"subs",
               "Noun, common, masculine":"subs","Noun, common, feminine":"subs",
               "Noun, common, neuter":"subs","Adjective":"adjv",
               "Adjective, comparative":"adjv","Adjective, superlative":"adjv",
               "Verb":"verb","Adverb":"advb","Adverb, comparative":"advb",
               "Adverb, superlative":"advb","Adverb, locative":"advb",
               "Adverb, directional":"advb","Adverb, temporal":"advb",
               "Conjunction":"conj","Conjunction, clitic":"conj","Interjection":"intj"}
    pos_defs = {}
    for n in api.F.otype.s("grammar_pos"):
        name = label(n)
        pos = pos_map.get(name)
        if name.startswith("Preposition, +"):
            pos = "prep"
        attrs = {"sp":pos} if pos else {}
        if name.startswith("Noun, common, "):
            attrs["lexical_gender"] = {"masculine":"m","feminine":"f","neuter":"n"}[name.rsplit(", ",1)[1]]
        pos_defs[n] = attrs
        put(n,attrs)
    lex_pos = {}
    for lex in api.F.otype.s("lex"):
        options = []
        for pos_node in children(lex,"lemmas_pos"):
            targets = api.E.pos_reference.f(pos_node)
            attrs = pos_defs[targets[0]] if len(targets)==1 else {}
            put(pos_node,attrs)
            options.append(attrs)
        lex_pos[lex] = consensus(options)
        put(lex,lex_pos[lex])
        put(lex,{"languageISO":"got"})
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
                lex_targets = api.E.lemma_reference.f(lemma)
                if len(lex_targets)==1:
                    common.update({k:v for k,v in lex_pos.get(lex_targets[0],{}).items() if k=="sp"})
                put(lemma,common)
                if api.F.attr_subtoken.v(lemma) is not None:
                    complex_word = True
                options.append(common)
        if not complex_word:
            put(word,consensus(options))
