"""Resolve external facsimile links without redistributing images."""
from collections import defaultdict
from html.parser import HTMLParser
import re
from urllib.parse import urljoin, urlparse
from pathlib import Path
from convert_ud import download

INDEX = "https://www.modeemi.fi/~david/Codex_Argenteus/contents.html"
class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href = None
        self.parts = []
        self.entries = defaultdict(set)
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.href = dict(attrs).get("href")
            self.parts = []
    def handle_data(self,data):
        if self.href:
            self.parts.append(data)
    def handle_endtag(self,tag):
        if tag!="a" or not self.href:
            return
        text = " ".join("".join(self.parts).split())
        m = re.match(r"^(\d+)\s+.*?\bMs\.\s*(\d+)\s*([rv])\.?$",text)
        url = urljoin(INDEX,self.href)
        parsed = urlparse(url)
        if m and parsed.scheme=="https" and parsed.hostname=="www.modeemi.fi" and "/Codex_Argenteus/" in parsed.path:
            self.entries[(int(m[1]),int(m[2]),m[3])].add(url)
        self.href = None

def page_key(label):
    m = re.fullmatch(r"(\d+)\s*\(fol\.\s*(\d+)\s*([rv])\)",label)
    return (int(m[1]),int(m[2]),m[3]) if m else None

def links(directory):
    path = Path(directory)/"ca-index.html"
    if not path.exists():
        download(INDEX,path)
    parser = Index()
    parser.feed(path.read_text(encoding="latin-1"))
    if not parser.entries:
        raise ValueError("No matching facsimile index entries")
    return parser.entries
