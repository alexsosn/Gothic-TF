"""Verify one release checkout, including its source-specific rights files."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tf.fabric import Fabric

ROOT = Path(__file__).resolve().parent
COUNTS = {
    "tf/ud-1.0": {"word": 55336, "sentence": 5401},
    "editions/tf/proiel": {"token": 57211, "sentence": 5457, "ud_link": 0},
    "editions/tf/wulfila": {"word": 67404, "lex": 3655, "edition_app": 3801,
                            "dictionary_entry": 3593, "proiel_link": 0},
}


def check():
    files = subprocess.check_output(["git", "ls-files", "tf", "editions"], cwd=ROOT, text=True)
    assert {str(Path(f).parent) for f in files.splitlines() if f.endswith("/otype.tf")} == set(COUNTS)
    for path, counts in COUNTS.items():
        folder = ROOT / path
        assert (folder / "LICENSE.md").is_file() or (folder / "RIGHTS.md").is_file()
        api = Fabric(locations=str(folder), silent="deep").loadAll()
        assert api
        for kind, count in counts.items():
            assert len(api.F.otype.s(kind)) == count, (path, kind)
        print(path, counts)
    wulfila = ROOT / "editions/tf/wulfila"
    manifest = json.loads((wulfila / "SOURCE.json").read_text())
    for key, base in (("features", wulfila), ("source_sha256", wulfila / "original-xml")):
        actual = {p.name: sha256(p.read_bytes()).hexdigest() for p in base.glob(
            "*.tf" if key == "features" else "*.xml") if p.is_file()}
        assert actual and actual == manifest[key], key


if __name__ == "__main__":
    check()
