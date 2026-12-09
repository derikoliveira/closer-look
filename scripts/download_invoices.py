"""Download invoices: the Câmara expense quota (CEAP) annual JSON and a sample of receipt PDFs.

uv run scripts/download_invoices.py --year 2026 --limit 50
"""

import argparse
import io
import json
import random
import time
import urllib.request
import zipfile
from pathlib import Path

ZIP_URL = "https://www.camara.leg.br/cotas/Ano-{year}.json.zip"
TIMEOUT_SECONDS = 60
REQUEST_INTERVAL_SECONDS = 0.5  # Be polite to the server.


def main() -> None:
    args = parse_args()
    out = args.out / str(args.year)
    pdf_dir = out / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)

    json_path = out / f"Ano-{args.year}.json"
    if not json_path.exists():
        zip_url = ZIP_URL.format(year=args.year)
        print(f"downloading {zip_url}")
        with zipfile.ZipFile(io.BytesIO(fetch(zip_url))) as archive:
            archive.extract(json_path.name, out)
    assert json_path.exists()

    rows = json.loads(json_path.read_text(encoding="utf-8"))["dados"]
    with_pdf = [row for row in rows if row["urlDocumento"].endswith(".pdf")]
    sample = random.Random(args.seed).sample(with_pdf, min(args.limit, len(with_pdf)))
    assert len(sample) <= args.limit
    print(f"{len(rows)} expenses, {len(with_pdf)} with PDF, sampling {len(sample)}")

    for index, row in enumerate(sample, 1):
        path = pdf_dir / f"{row['idDocumento']}.pdf"
        if path.exists():
            continue
        progress = f"[{index}/{len(sample)}] {path.name}"
        try:
            path.write_bytes(fetch(row["urlDocumento"]))
            print(progress)
        except OSError as error:
            print(f"{progress} failed: {error}")
        time.sleep(REQUEST_INTERVAL_SECONDS)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--limit", type=int, default=50, help="number of PDFs to sample")
    parser.add_argument("--seed", type=int, default=42, help="sample seed, for reproducibility")
    parser.add_argument("--out", type=Path, default=Path("data/invoices"))
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1")
    return args


def fetch(url: str) -> bytes:
    assert url.startswith("https://"), url
    request = urllib.request.Request(url, headers={"User-Agent": "closer-look/0.1"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read()


if __name__ == "__main__":
    main()
