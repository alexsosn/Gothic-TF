"""Import English glossary candidates from Braune/Balg (1895), Gutenberg 50336.
Conservative headword matching; retain full source entry and never merge homonyms.
"""
import argparse, hashlib, json, re, unicodedata
from collections import defaultdict
from pathlib import Path
from html.parser import HTMLParser

URL="https://www.gutenberg.org/files/50336/50336-h/50336-h.htm"

def key(s):
    s=unicodedata.normalize("NFD",s.casefold())
    return "".join(c for c in s if not unicodedata.combining(c) and c not in "-*").strip()

class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active=False
        self.buf=[]
        self.rows=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("p","h2","h3"):
            self.active=True
            self.buf=[]
    def handle_data(self,data):
        if self.active:self.buf.append(data)
    def handle_endtag(self,tag):
        if self.active and tag in ("p","h2","h3"):
            self.rows.append(re.sub(r"\s+"," ","".join(self.buf)).strip())
            self.active=False

def parse(raw):
    p=Paragraphs()
    p.feed(raw.decode("utf-8-sig"))
    active=False
    out=defaultdict(list)
    for line in p.rows:
        if line.strip(".").upper()=="GLOSSARY":
            active=True
            continue
        if not active:continue
        if line.startswith(("TRANSCRIBER'S NOTES","G. H. BALG'S GOTHIC PUBLICATIONS","*** END")):break
        m=re.match(r"^([*\-]?[a-zþƕáéíóúâêîôûäëïöüāēīōū]+(?:-[a-zþƕáéíóúâêîôûäëïöüāēīōū]+)*),\s*(.+)$",line,re.I)
        if not m:continue
        head,body=m.groups()
        # Explicit grammatical label and paradigm reference. Reject unparsed entries.
        g=re.match(r"^((?:m|f|n|adj|adv|prn|prep|conj|num|interj|stv|wv|anv|v|prsp|prt|pp|part|pron|indef|dem|rel|interr|pers|refl)\.\s*(?:\([^)]*\))?)\s*,\s*(.+)$",body,re.I)
        ref=re.fullmatch(r"(.+?);\s*s\.\s*([^.;]+)\.",body)
        if ref:
            out[key(head)].append(dict(headword=head,pos=ref[1],reference=ref[2],entry=line))
            continue
        # The reflexive paradigm is a grammatical article, not a short gloss.
        # Preserve its original discussion; the English equivalents below are
        # explicitly editorial summaries of the paradigm, not verbatim quotes.
        if key(head)=="seina" and body.startswith("refl. prn. gen.; dat. sis, acc. sik,"):
            out[key(head)].append(dict(headword=head,pos="refl. prn.",gloss="reflexive pronoun (himself, herself, itself, themselves)",entry=line,gloss_kind="editorial grammatical summary",source_section="150"))
            continue
        if not g:continue
        pos,definition=g.groups()
        gloss=re.split(r";|\s+\[|\.—Cpd\.",definition,maxsplit=1)[0].strip()
        if not gloss or not re.search(r"[a-z]{2}",gloss,re.I):continue
        out[key(head)].append(dict(headword=head,pos=pos,gloss=gloss,entry=line))
    return dict(out)

def main():
    a=argparse.ArgumentParser()
    a.add_argument("source",type=Path)
    a.add_argument("--output",type=Path,default=Path("site/english-glossary.json"))
    args=a.parse_args()
    raw=args.source.read_bytes()
    entries=parse(raw)
    assert len(entries)>500, f"Unexpected glossary inventory: {len(entries)}"
    assert any("word" in r.get("gloss","").lower() for r in entries.get("waurd",[]))
    assert any(key(r.get("reference",""))=="seina" for r in entries.get("sik",[])), "Missing sik cross-reference"
    args.output.write_text(json.dumps(dict(license="Public domain historical text (US); Project Gutenberg transcription",source=URL,edition="Wilhelm Braune, translated and edited by G. H. Balg (1895), Project Gutenberg 50336",sha256=hashlib.sha256(raw).hexdigest(),method="Normalized headword candidates; explicit grammar labels; no sense disambiguation",entries=entries),ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    def resolve(head):
        queue=[key(head)]
        seen=set()
        found=[]
        for k in queue:
            if k in seen:continue
            seen.add(k)
            for row in entries.get(k,[]):
                if row.get("gloss"):found.append(row)
                if row.get("reference"):queue.append(key(row["reference"]))
        return found
    assert resolve("sik"),"Unresolved sik reference"
    corpus=args.output.parent/"corpus.json"
    if corpus.exists():
        from collections import Counter
        tokens=[t for sentence in json.loads(corpus.read_text(encoding="utf-8")) for t in sentence["tokens"]]
        missing_path=args.output.parent/"wiktionary-missing.json"
        missing=json.loads(missing_path.read_text(encoding="utf-8"))
        covered=[row for row in missing if resolve(row["lemma"])]
        counts=Counter(t.get("upos","") for t in tokens if resolve(t.get("lemma","")))
        audit=dict(total_tokens=len(tokens),historical_lemma_matches=sum(counts.values()),historical_by_pos=dict(counts),additional_candidate_tokens=sum(row["count"] for row in covered),additional_candidates=covered)
        args.output.with_name("historical-coverage.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
        print("Historical coverage:",json.dumps(audit,ensure_ascii=False))
    print("English glossary:",len(entries),"headwords",sum(map(len,entries.values())),"entries")

if __name__=="__main__":
    main()
