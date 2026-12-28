#!/usr/bin/env python3
"""Restore private v22 generated data from the owner-held exact release archive.
Does not fetch or publish any files. Does not overwrite code or existing differing files.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, zipfile
EXPECTED = "40cfcaffbb703e173cea8900444bced046049cead55d2101b7146ce12f4acaf4"
ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path)
parser.add_argument("--include-hosting", action="store_true", help="Restore original owner-private Site identity only if operating that Site")
args = parser.parse_args()
with args.archive.open("rb") as f:
    if hashlib.file_digest(f, "sha256").hexdigest() != EXPECTED:
        raise SystemExit("Archive SHA-256 mismatch; aborting")
restored = unchanged = 0
with zipfile.ZipFile(args.archive) as z:
    for entry in z.infolist():
        p = PurePosixPath(entry.filename)
        if entry.is_dir() or p.is_absolute() or ".." in p.parts:
            continue
        name = p.as_posix()
        is_generated = (name.startswith("public/data/") or (name.startswith("app/data/") and p.suffix == ".json") or name == "worker/photo-packs.generated.json" or (name.startswith("research/") and p.suffix in {".json", ".jsonl", ".csv", ".tsv", ".log", ".sha256", ".txt"}) or (args.include_hosting and name == ".openai/hosting.json"))
        if not is_generated:
            continue
        target = ROOT.joinpath(*p.parts)
        if not target.resolve().is_relative_to(ROOT.resolve()):
            raise SystemExit(f"Unsafe restore path: {name}")
        content = z.read(entry)
        if target.exists():
            if target.read_bytes() != content:
                raise SystemExit(f"Existing differing generated file; resolve manually: {name}")
            unchanged += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        restored += 1
print(f"Restored {restored}; {unchanged} already identical. No code overwritten.")
