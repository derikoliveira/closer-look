"""Ground truth from the Câmara expense quota (CEAP) annual JSON."""

import json
import re
from pathlib import Path

CPF_LENGTH = 11


def load_rows(json_path: Path) -> list[dict]:
    rows = json.loads(json_path.read_text(encoding="utf-8"))["dados"]
    assert isinstance(rows, list), type(rows)
    return rows


def truths(rows: list[dict]) -> dict[str, dict[str, str]]:
    """Hand-entered fields per document id, raw (not normalized)."""
    result = {
        str(row["idDocumento"]): {
            "supplier": row["fornecedor"],
            "tax_id": row["cnpjCPF"],
            "number": row["numero"],
            "date": row["dataEmissao"],
            "total": row["valorDocumento"],
        }
        for row in rows
        if "idDocumento" in row  # A few airfare rows have no document.
    }
    assert len(result) <= len(rows)
    return result


def person_names(rows: list[dict]) -> set[str]:
    """Natural persons CEAP names: suppliers with a CPF and airfare passengers."""
    suppliers = {
        row["fornecedor"] for row in rows if len(re.sub(r"\D", "", row["cnpjCPF"])) == CPF_LENGTH
    }
    passengers = {row["passageiro"] for row in rows if row.get("passageiro")}
    return suppliers | passengers
