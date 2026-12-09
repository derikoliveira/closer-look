"""Anonymized dataset: each sampled PDF's text and its CEAP truth, with personal data swapped.

uv run scripts/anonymize.py --year 2026

The only step that reads the PDFs and CEAP's raw fields; everything after it, the model
included, reads data/anon/<year>/ (text/<doc>.txt and truth.json). Scans are skipped.

Names swapped: CEAP's suppliers with a CPF and passengers, plus data/private/names.txt (one per
line) for the people the review finds. Every valid CPF, e-mail and phone is swapped. Pseudonyms
persist in data/private/pseudonyms.json, so reruns give the same values.

review.txt lists the lines where a person usually appears (buyer, CPF, client): read it, add any
name left to names.txt and rerun.
"""

import argparse
import json
import random
import re
from pathlib import Path

from closer_look.adapters.ceap import load_rows, person_names, truths
from closer_look.adapters.pymupdf_reader import PyMuPDFReader
from closer_look.anonymization import Anonymizer

REVIEW_PATTERN = re.compile(
    r"cpf|nome|tomador|destinat|cliente|passageiro|recebedor|consumidor|h[oó]spede", re.I
)


def main() -> None:
    args = parse_args()
    base = args.data / str(args.year)
    rows = load_rows(base / f"Ano-{args.year}.json")
    names_path = args.private / "names.txt"
    pseudonyms_path = args.private / "pseudonyms.json"
    extra_names = names_path.read_text(encoding="utf-8").splitlines() if names_path.exists() else []
    pseudonyms = (
        json.loads(pseudonyms_path.read_text(encoding="utf-8")) if pseudonyms_path.exists() else {}
    )
    assert isinstance(pseudonyms, dict), type(pseudonyms)
    pseudonyms_loaded_count = len(pseudonyms)
    anonymize = Anonymizer(person_names(rows) | set(extra_names), pseudonyms, random.Random())
    all_truths = truths(rows)

    out = args.out / str(args.year)
    (out / "text").mkdir(parents=True, exist_ok=True)
    reader = PyMuPDFReader()
    anon_truths, review, scans_count = {}, [], 0
    pdf_paths = sorted((base / "pdf").glob("*.pdf"))
    for path in pdf_paths:
        assert path.stem in all_truths, f"{path.stem} is not in CEAP"
        text = reader.read(path)
        if not text.strip():
            scans_count += 1
            continue
        text = anonymize(text)
        (out / "text" / f"{path.stem}.txt").write_text(text, encoding="utf-8")
        anon_truths[path.stem] = {
            field: anonymize(value) for field, value in all_truths[path.stem].items()
        }
        lines = text.splitlines()
        # The line after a label too: names often sit under their label.
        lines = [
            "\n".join(line.strip() for line in lines[index : index + 2])
            for index, line in enumerate(lines)
            if REVIEW_PATTERN.search(line)
        ]
        review += [f"## {path.stem}", *lines, ""]

    assert len(anon_truths) + scans_count == len(pdf_paths)
    assert len(pseudonyms) >= pseudonyms_loaded_count, "pseudonyms are never dropped"
    (out / "truth.json").write_text(json.dumps(anon_truths, ensure_ascii=False, indent=1))
    (out / "review.txt").write_text("\n".join(review), encoding="utf-8")
    args.private.mkdir(parents=True, exist_ok=True)
    pseudonyms_path.write_text(json.dumps(pseudonyms, ensure_ascii=False, indent=1))
    print(f"{len(anon_truths)} documents anonymized, {scans_count} scans skipped")
    print(f"{len(pseudonyms)} pseudonyms; check {out / 'review.txt'}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--data", type=Path, default=Path("data/invoices"))
    parser.add_argument("--private", type=Path, default=Path("data/private"))
    parser.add_argument("--out", type=Path, default=Path("data/anon"))
    return parser.parse_args()


if __name__ == "__main__":
    main()
