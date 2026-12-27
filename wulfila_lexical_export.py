"""Local-only lexical projection; native TF graph remains authoritative."""
def lexical_export(api):
    F,E=api.F,api.E
    def f(name,n):
        return api.Fs(name).v(n) if name in api.Fall() else None
    def children(n,kind=None):
        return sorted((c for c in E.xml_parent.t(n) if kind is None or F.otype.v(c)==kind),
                      key=lambda c:f("xml_ordinal",c))
    def tree(n):
        return dict(tag=f("xml_tag",n),text=f("xml_text",n),tail=f("xml_tail",n),
                    attrs={k[5:]:v for k in api.Fall() if k.startswith("attr_") and (v:=f(k,n)) is not None},
                    children=[tree(c) for c in children(n)])
    def label(n):
        return " ".join(f("xml_text",c) or "" for c in children(n,"grammar_name"))
    lexemes={}
    def plain(n):
        return (f("xml_text",n) or "")+"".join(plain(c)+(f("xml_tail",c) or "") for c in children(n))
    for n in F.otype.s("lex"):
        key=f("attr_id",n)
        assert key and key not in lexemes
        forms=children(n,"lemmas_form")
        assert len(forms)==1, key
        headword=plain(forms[0]).strip()
        assert headword, key
        lexemes[key]=dict(headword=headword,record=tree(n),pos=[label(t) for c in children(n,"lemmas_pos") for t in E.pos_reference.f(c)],
                          dictionary=[tree(d) for d in E.dictionary_lemma.t(n)])
    analyses={}
    for n in F.otype.s("word"):
        groups=[]
        for a in children(n,"tokens_analysis"):
            options=[]
            for l in children(a,"tokens_lemma"):
                targets=E.lemma_reference.f(l)
                options.append(dict(ref=f("attr_ref",l),lexeme=f("attr_id",targets[0]) if len(targets)==1 else None,
                                    subtoken=f("attr_subtoken",l),
                                    tags=[dict(ref=f("attr_ref",t),labels=[label(g) for g in E.tag_reference.f(t)]) for t in children(l,"tokens_tag")],
                                    source=tree(l)))
            groups.append(dict(verified=f("attr_verified",a),options=options,source=tree(a)))
        analyses[f("attr_id",n)]=dict(groups=groups,subtokens=[tree(c) for c in children(n) if "subtoken" in F.otype.v(c)])
    assert len(lexemes)==3655
    assert len(analyses)==67404
    assert sum(len(v["groups"]) for v in analyses.values())==66728
    assert sum(len(v["dictionary"]) for v in lexemes.values())==3573
    return dict(lexemes=lexemes,analyses=analyses)
