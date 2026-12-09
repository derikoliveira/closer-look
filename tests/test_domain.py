from closer_look.domain import normalize


def test_normalize_matches_ceap_and_model_formats():
    assert normalize("tax_id", "370.698.530/0043-2 ") == normalize("tax_id", "37.069.853/0004-32")
    assert normalize("number", "000091546") == "91546"
    assert normalize("date", "2026-01-27T00:00:00") == normalize("date", "27/01/2026")
    assert normalize("total", "1628.78") == normalize("total", 1628.78)
    assert normalize("total", "1467") == "1467.00"
    assert normalize("supplier", "  ") is None
    assert normalize("supplier", "(.)") is None
