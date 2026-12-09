import random
import re

import pytest

from closer_look.anonymization import Anonymizer, is_cpf


def test_cpf_check_digits():
    assert is_cpf("52998224725")
    assert not is_cpf("52998224724")
    assert not is_cpf("11111111111")


def test_swaps_cpfs_and_names_consistently():
    pseudonyms = {}
    anonymize = Anonymizer(["JOSÉ DA SILVA", "Maria"], pseudonyms, random.Random(0))
    text = (
        "TOMADOR: José  da Silva. CPF: 529.982.247-25\n"
        "Cliente: JOSE DA SILVA 52998224725\n"
        "CNPJ 37.069.853/0004-32 Fone 52998224724 Maria"
    )
    out = anonymize(text)
    assert "529.982.247-25" not in out and "52998224725" not in out
    assert "Silva" not in out and "SILVA" not in out
    assert "37.069.853/0004-32" in out  # A CNPJ is kept.
    assert "52998224724" in out  # Not a valid CPF.
    assert "Maria" in out  # Single words are not names.
    cpf = pseudonyms["52998224725"]
    assert is_cpf(cpf) and cpf in out and f"{cpf[:3]}.{cpf[3:6]}" in out
    name = pseudonyms["jose da silva"]
    assert name in out and name.upper() in out
    # Same pseudonyms when anonymizing the ground truth later.
    again = Anonymizer(["José da Silva"], pseudonyms, random.Random(1))
    assert again("JOSÉ DA SILVA, 529.982.247-25") == f"{name.upper()}, {out.split('CPF: ')[1][:14]}"


def test_swaps_mistyped_cpfs_after_label_only():
    pseudonyms = {}
    anonymize = Anonymizer(["SOUZA/FULANA"], pseudonyms, random.Random(0))
    text = (
        "CPF:123456789012, inscrito no CPF 987.654.321- Pax SOUZA/FULANA\n"
        "CPF/CNPJ\n04.617.596/0001-24 CPF 111 444 777-35 CPF\n04274096000137"
    )
    out = anonymize(text)
    assert "123456789012" not in out and "987.654.321" not in out and "FULANA" not in out
    assert out.count("CPF:") == 1 and "-" in out.split("CPF ")[1][:12]
    assert "04.617.596/0001-24" in out  # A CNPJ under a CPF/CNPJ header is kept.
    assert "04274096000137" in out and "111 444 777-35" not in out


def test_pseudonyms_run_out_with_an_error():
    pseudonyms = {}
    anonymize = Anonymizer([], pseudonyms, random.Random(0))
    anonymize._new_cpf = lambda: "11144477735"  # Every draw is the same value.
    anonymize("529.982.247-25")  # Takes the only value left: none is used yet.
    with pytest.raises(RuntimeError):
        anonymize("390.533.447-05")  # Its only draw is taken.


def test_swaps_emails_and_phones():
    pseudonyms = {}
    anonymize = Anonymizer([], pseudonyms, random.Random(0))
    out = anonymize("FULANO@GMAIL.COM, (81) 98659-8102, 3256-2190, CEP 97670-000 e 1000620-420558")
    assert "GMAIL" not in out and "@EXEMPLO.COM.BR" in out
    assert "98659-8102" not in out and "3256-2190" not in out
    assert re.search(r"\(\d\d\) \d{5}-\d{4}", out)  # Same format, DDD included.
    assert "97670-000" in out and "1000620-420558" in out  # Not phones.
    assert anonymize(out) == out  # Synthetic values are left alone.
