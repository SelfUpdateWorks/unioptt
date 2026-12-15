"""
inspect_dataset.py — look inside a downloaded dataset before writing an importer.

    python scripts/inspect_dataset.py app/data/_external/discover_uni.zip
    python scripts/inspect_dataset.py app/data/_external/Most-Recent-Field-of-Study.zip
    python scripts/inspect_dataset.py app/data/_external/            # every archive in a folder

WHY THIS EXISTS
Writing a parser against a dataset you have not opened is guessing. Column
names, delimiters, encodings and suppression markers are never quite what the
documentation implies, and a mapping built on an assumption fails silently —
it produces records, just wrong ones. That is the same failure mode as every
defect in docs/psychometric-findings-log.md.

So: open it, print what is actually there, then write the importer against
what we saw.

This reads **local files only**. Nothing is downloaded. The UK dataset sits
behind a terms-and-conditions acceptance and the operator clicks through it;
a script that fetched around that would be helping itself to data on terms
nobody agreed to.

Prints per table: row count, every column, how many rows have a value in it,
and two example values. Nothing is written anywhere.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

MAX_SAMPLE_ROWS = 4000      # enough to judge fill rates; keeps big files fast
EXAMPLES = 2


def human(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def sniff_text(raw: bytes) -> tuple[str, str]:
    """Return (decoded text, encoding used). UK and US files disagree on this."""
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8 (with replacements)"


def describe_csv(name: str, raw: bytes) -> None:
    text, enc = sniff_text(raw)
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delim = dialect.delimiter
    except csv.Error:
        delim = ","

    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    cols = reader.fieldnames or []
    filled: Counter = Counter()
    examples: dict[str, list[str]] = {c: [] for c in cols}
    rows = 0
    for row in reader:
        rows += 1
        if rows <= MAX_SAMPLE_ROWS:
            for c in cols:
                v = (row.get(c) or "").strip()
                if v:
                    filled[c] += 1
                    if len(examples[c]) < EXAMPLES and v not in examples[c]:
                        examples[c].append(v[:48])
        elif rows > 200_000:
            break

    scanned = min(rows, MAX_SAMPLE_ROWS)
    print(f"\n  ── {name}")
    print(f"     {rows:,} rows · {len(cols)} columns · {enc} · delimiter {delim!r}")
    if not cols:
        print("     (no header row found)")
        return
    width = max(len(c) for c in cols)
    for c in cols:
        pct = (filled[c] / scanned * 100) if scanned else 0
        ex = " | ".join(examples[c]) if examples[c] else "—"
        flag = "  " if pct > 5 else " ·"     # · marks a column that is nearly always empty
        print(f"    {flag}{c:<{width}}  {pct:5.1f}%  {ex}")


def describe_json(name: str, raw: bytes) -> None:
    text, enc = sniff_text(raw)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"\n  ── {name}  (not valid JSON: {e})")
        return
    print(f"\n  ── {name}  · {enc}")
    if isinstance(data, list):
        print(f"     list of {len(data):,}")
        if data and isinstance(data[0], dict):
            for k in list(data[0])[:40]:
                print(f"       {k}: {str(data[0][k])[:60]}")
    elif isinstance(data, dict):
        print(f"     object with keys: {list(data)[:30]}")


def describe_xml(name: str, raw: bytes, size: int) -> None:
    """Just the first elements — a full parse of a 1 GB XML is not the point here."""
    text, _ = sniff_text(raw[:20000])
    tags = []
    for part in text.split("<")[1:60]:
        tag = part.split(">")[0].split()[0].lstrip("/?!")
        if tag and tag not in tags and not tag.startswith("--"):
            tags.append(tag)
    print(f"\n  ── {name}  ({human(size)})")
    print(f"     first element names: {', '.join(tags[:25])}")
    print("     (XML: tell me which element holds one course and I will parse it)")


def inspect_archive(path: Path) -> None:
    print(f"\n{'='*78}\n{path.name}  ({human(path.stat().st_size)})\n{'='*78}")
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        print("  not a zip file — skipping")
        return

    members = [m for m in zf.infolist() if not m.is_dir()]
    print(f"{len(members)} file(s) inside:")
    for m in sorted(members, key=lambda m: -m.file_size):
        print(f"   {human(m.file_size):>9}  {m.filename}")

    for m in sorted(members, key=lambda m: -m.file_size):
        low = m.filename.lower()
        if m.file_size > 300 * 1024 * 1024:
            print(f"\n  ── {m.filename}: {human(m.file_size)}, too large to scan here")
            continue
        raw = zf.read(m)
        if low.endswith((".csv", ".tsv", ".txt")):
            describe_csv(m.filename, raw)
        elif low.endswith(".json"):
            describe_json(m.filename, raw)
        elif low.endswith((".xml", ".xsd")):
            describe_xml(m.filename, raw, m.file_size)


def inspect_plain(path: Path) -> None:
    print(f"\n{'='*78}\n{path.name}  ({human(path.stat().st_size)})\n{'='*78}")
    raw = path.read_bytes()
    low = path.name.lower()
    if low.endswith((".csv", ".tsv", ".txt")):
        describe_csv(path.name, raw)
    elif low.endswith(".json"):
        describe_json(path.name, raw)
    elif low.endswith((".xml", ".xsd")):
        describe_xml(path.name, raw, path.stat().st_size)
    else:
        print("  unrecognised file type")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="a .zip/.csv/.json/.xml file, or a folder of them")
    args = ap.parse_args()

    p = Path(args.target).expanduser()
    if not p.exists():
        sys.exit(f"Not found: {p}\nDownload the dataset first and put it there.")

    targets = sorted(p.iterdir()) if p.is_dir() else [p]
    targets = [t for t in targets if t.is_file() and not t.name.startswith(".")]
    if not targets:
        sys.exit(f"No files in {p}")

    for t in targets:
        if t.suffix.lower() == ".zip":
            inspect_archive(t)
        else:
            inspect_plain(t)

    print("\nDone. Paste this output back and the importer gets written "
          "against the real columns, not the documentation's idea of them.")


if __name__ == "__main__":
    main()
