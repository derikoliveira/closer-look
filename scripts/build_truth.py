"""Ground-truth sheet to check by hand: CEAP's fields for each anonymized document.

uv run scripts/anonymize.py --year 2026  # first
uv run scripts/build_truth.py --year 2026

One row per document, prefilled from CEAP and normalized. Check each row against the PDF:
fix any wrong value, then set status to "ok" or "corrected" and say what changed in note.
A person's name or CPF is the synthetic one in data/anon/<year>/text/<doc>.txt, not the PDF's.
The share of "corrected" rows is the noise of CEAP's hand-entered fields.
Rerunning keeps rows already checked, so a bigger sample only adds new documents.
"""

import argparse
import csv
import json
from pathlib import Path

from closer_look.domain import FIELDS, normalize

# issuer_cnpj is kept apart from tax_id so the split by issuer never depends on a correction.
COLUMNS = ["doc", "issuer_cnpj", *FIELDS, "status", "note"]
STATUSES = ("pending", "ok", "corrected")


def main() -> None:
    args = parse_args()
    base = args.data / str(args.year)
    truths = json.loads((base / "truth.json").read_text(encoding="utf-8"))
    out_path = args.out / f"{args.year}.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    checked = {}
    if out_path.exists():
        with out_path.open(newline="") as existing:
            checked = {row["doc"]: row for row in csv.DictReader(existing)}
    assert all(row["status"] in STATUSES for row in checked.values())

    rows = [checked.get(doc) or prefill(doc, truth) for doc, truth in sorted(truths.items())]

    with out_path.open("w", newline="") as out_file:
        writer = csv.DictWriter(out_file, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    pending_count = sum(row["status"] == "pending" for row in rows)
    print(f"{len(rows)} documents ({pending_count} to check)")
    print(f"sheet in {out_path}")


def prefill(doc: str, truth: dict[str, str]) -> dict[str, str]:
    row = {field: normalize(field, truth[field]) or "" for field in FIELDS}
    row.update(doc=doc, issuer_cnpj=row["tax_id"], status="pending", note="")
    assert set(row) == set(COLUMNS)
    return row


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--data", type=Path, default=Path("data/anon"))
    parser.add_argument("--out", type=Path, default=Path("data/truth"))
    return parser.parse_args()


if __name__ == "__main__":
    main()
