"""Conservative exact-form candidates across Greek editions within one verse."""
import unicodedata

def normalize(form):
    return "".join(c for c in unicodedata.normalize("NFD", form.casefold())
                   if unicodedata.category(c).startswith("L"))

def candidates(left, right):
    """Return all exact-form pairs on optimal LCS paths and mandatory pairs.

    Indices are zero-based. Mandatory means present in every optimal LCS
    alignment, not independently verified philological equivalence.
    """
    a, b = list(map(normalize,left)), list(map(normalize,right))
    n,m = len(a),len(b)
    prefix = [[0]*(m+1) for _ in range(n+1)]
    suffix = [[0]*(m+1) for _ in range(n+1)]
    for i in range(n):
        for j in range(m):
            prefix[i+1][j+1] = max(prefix[i][j+1],prefix[i+1][j],
                prefix[i][j]+int(bool(a[i]) and a[i]==b[j]))
    for i in range(n-1,-1,-1):
        for j in range(m-1,-1,-1):
            suffix[i][j] = max(suffix[i+1][j],suffix[i][j+1],
                suffix[i+1][j+1]+int(bool(a[i]) and a[i]==b[j]))
    length = prefix[n][m]
    ranks = {}
    for i in range(n):
        for j in range(m):
            if a[i] and a[i]==b[j] and prefix[i][j]+1+suffix[i+1][j+1]==length:
                ranks.setdefault(prefix[i][j]+1,[]).append((i,j))
    return {pair: ("mandatory_lcs" if len(pairs)==1 else "ambiguous_lcs")
            for pairs in ranks.values() for pair in pairs}


def lemma_gap_candidates(left, right, left_lemmas, right_lemmas, exact):
    """Conservative second pass between mandatory exact anchors.

    Only previously unmatched tokens, unique normalized lemma on both sides
    within the gap, and monotonic noncrossing candidates are admitted.
    This is weaker evidence than exact-form LCS.
    """
    anchors = [(-1,-1)] + sorted(pair for pair,status in exact.items()
                                  if status == "mandatory_lcs") + [(len(left),len(right))]
    used_left = {i for i,j in exact}
    used_right = {j for i,j in exact}
    result = {}
    for (a,b),(c,d) in zip(anchors, anchors[1:]):
        lm, rm = {}, {}
        for i in range(a+1,c):
            key = normalize(left_lemmas[i] or "")
            if key:
                lm.setdefault(key,[]).append(i)
        for j in range(b+1,d):
            key = normalize(right_lemmas[j] or "")
            if key:
                rm.setdefault(key,[]).append(j)
        pairs = sorted((v[0],rm[k][0]) for k,v in lm.items()
                       if len(v)==1 and len(rm.get(k,[]))==1
                       and v[0] not in used_left and rm[k][0] not in used_right)
        for i,j in pairs:
            if all((i-x)*(j-y)>0 for x,y in pairs if (x,y)!=(i,j)) and all(
                    (i-x)*(j-y)>0 for x,y in exact):
                result[i,j] = "unique_lemma_gap"
    return result
