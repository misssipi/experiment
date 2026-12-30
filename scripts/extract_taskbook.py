"""Extract all Word text parts and record immutable input hashes (stdlib only)."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

def extract(path: Path) -> str:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    chunks = []
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if name.startswith("word/") and name.endswith(".xml"):
                root = ET.fromstring(archive.read(name))
                paragraphs = ["".join(t.text or "" for t in p.findall(".//w:t", ns))
                              for p in root.findall(".//w:p", ns)]
                if any(paragraphs):
                    chunks.extend([f"[{name}]", *paragraphs])
    return "\n".join(chunks) + "\n"

if __name__ == "__main__":
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    taskbook = ROOT / "任务书.docx"
    (out / "taskbook_extracted.txt").write_text(extract(taskbook), encoding="utf-8")
    manifest = {p.name: {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                          "bytes": p.stat().st_size}
                for p in [taskbook, ROOT / "RESEARCH_PROMPT.md"]}
    (out / "input_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))
