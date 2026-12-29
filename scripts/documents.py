"""Leest de mappen in src/ en zet een overzicht als JSON in index.html (tussen /*DOCS*/ en /*END_DOCS*/).

Gebruik:  python3 scripts/documents.py
Draai opnieuw nadat je bestanden in src/ hebt toegevoegd, verwijderd of hernoemd.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
INDEX = ROOT / "index.html"

# Mappen in src/ die geen bouwdossier zijn (foto's van anderen en tekeningen van de nieuwe keuken).
EXCLUDE = {"Anderen", "Keuken"}

# Mappen waarvan de naam geen kenmerk/omschrijving in het standaardformaat bevat.
OVERRIDES = {
    "1969 016": {"code": "1969-016", "title": "Oprichten woning (oorspronkelijke bouw)", "year": 1969},
}


def describe(name):
    if name in OVERRIDES:
        return OVERRIDES[name]
    # Bijv. "BV-99-202 Prins Mauritslaan 8 Uitbreiden woning"
    m = re.match(r"(BV-(\d{2})-\d+)\s+(.*)", name)
    if not m:
        return {"code": name, "title": "", "year": None}
    yy = int(m.group(2))
    title = re.sub(r"^Prins Mauritslaan [\d en]+\s+", "", m.group(3)).strip()
    return {"code": m.group(1), "title": title[:1].upper() + title[1:], "year": (1900 if yy > 30 else 2000) + yy}


def nice_name(stem):
    stem = re.sub(r"_Geanonimiseerd$", "", stem)
    stem = re.sub(r"^\d+_", "", stem)  # "1_Aanvraag_001" -> "Aanvraag 001"
    return stem.replace("_", " ")


def files_in(folder):
    out = []
    for f in sorted(folder.rglob("*"), key=lambda p: str(p).lower()):
        if not f.is_file() or f.name.startswith("."):
            continue
        rel = f.relative_to(folder)
        out.append({
            "name": nice_name(f.stem),
            "group": nice_name(str(rel.parent)) if rel.parent != Path(".") else "",
            "path": f.relative_to(ROOT).as_posix(),
            "type": f.suffix.lstrip(".").lower(),
            "size": f.stat().st_size,
        })
    return out


def main():
    folders = []
    for d in sorted(p for p in SRC.iterdir() if p.is_dir() and p.name not in EXCLUDE):
        info = describe(d.name)
        folders.append({**info, "folder": d.name, "files": files_in(d)})
    folders.sort(key=lambda f: (f["year"] or 9999, f["code"]))

    payload = json.dumps(folders, ensure_ascii=False, separators=(",", ":"))
    html = INDEX.read_text(encoding="utf-8")
    new, n = re.subn(r"/\*DOCS\*/.*?/\*END_DOCS\*/", lambda _: f"/*DOCS*/{payload}/*END_DOCS*/", html, flags=re.S)
    if n != 1:
        raise SystemExit("Markering /*DOCS*/ ... /*END_DOCS*/ niet (precies één keer) gevonden in index.html")
    INDEX.write_text(new, encoding="utf-8")
    print(f"{len(folders)} mappen, {sum(len(f['files']) for f in folders)} bestanden in index.html gezet")


if __name__ == "__main__":
    main()
