from pathlib import Path

import pymupdf


class PyMuPDFReader:
    def read(self, path: Path) -> str:
        assert path.suffix == ".pdf", path
        with pymupdf.open(path) as document:
            return "\n".join(page.get_text(sort=True) for page in document)
