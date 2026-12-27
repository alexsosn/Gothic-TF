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
