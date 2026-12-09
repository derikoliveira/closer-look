"""Swap CPFs, names, e-mails and phone numbers of natural persons for synthetic values. No I/O.

The same person always gets the same synthetic value (the pseudonyms dict, which the caller
persists), so a person stays consistent across documents and between a document and its truth.
"""

import random
import re
import unicodedata
from collections.abc import Callable, Iterable

# Formatted (123.456.789-09) or bare; not part of a longer number, a CNPJ or a date.
CPF_PATTERN = re.compile(r"(?<![\d./-])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d/])")
# Digits right after a CPF label, even mistyped, cut or spaced ("CPF:123456789012",
# "987.654.321-", "111 444 777-35").
LABELED_CPF_PATTERN = re.compile(r"(?<=CPF)(\W{0,3})((?>\d[\d.-]*(?: \d[\d.-]*)*))(?![\d/])", re.I)
LABELED_CPF_DIGITS = range(6, 13)  # A cut or mistyped CPF; 14 digits is a CNPJ, kept.
# Every e-mail and phone is swapped, a company's too: telling them apart is not worth the risk.
EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_PATTERN = re.compile(r"(?<![\d/.-])(?:\(\d{2}\)\s?|\d{2}\s)?9?\d{4}-\d{4}(?![\d/-])")
EMAIL_DOMAIN = "exemplo.com.br"  # Reserved for examples, never a real mailbox.
# Bounds the draws for an unused value; there are thousands of names and 10^9 CPFs to draw.
PSEUDONYM_ATTEMPTS_MAX = 1000
NAME_WORDS_MIN = 2  # A single word ("Maria") would also hit company names and common words.
ACCENTED = {"a": "aáàâãä", "e": "eéèêë", "i": "iíìîï", "o": "oóòôõö", "u": "uúùûü", "c": "cç"}

FIRST_NAMES = (
    "Ana", "Bruno", "Carla", "Daniel", "Elisa", "Fábio", "Gabriela", "Hugo", "Isabel", "João",
    "Karina", "Lucas", "Marina", "Nelson", "Olívia", "Paulo", "Renata", "Sérgio", "Tânia", "Vítor",
)  # fmt: skip
SURNAMES = (
    "Almeida", "Barros", "Cardoso", "Duarte", "Esteves", "Farias", "Gomes", "Hoffmann", "Lacerda",
    "Moreira", "Nogueira", "Pacheco", "Queiroz", "Rezende", "Siqueira", "Teixeira", "Vasconcelos",
)  # fmt: skip


def fold(text: str) -> str:
    """Lowercase ASCII with single spaces: the key that identifies a person."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(ascii_text.casefold().split())


def cpf_check_digits(base: str) -> str:
    assert len(base) == 9 and base.isdigit(), base
    digits = [int(d) for d in base]
    for _ in range(2):
        weights = range(len(digits) + 1, 1, -1)
        digits.append(sum(d * w for d, w in zip(digits, weights, strict=True)) * 10 % 11 % 10)
    return "".join(map(str, digits[9:]))


def is_cpf(digits: str) -> bool:
    if len(digits) != 11 or not digits.isdigit() or len(set(digits)) == 1:
        return False
    return digits[9:] == cpf_check_digits(digits[:9])


def name_pattern(name: str) -> str:
    """Regex for a folded name that also matches its accented, any-case, any-spacing forms."""
    assert name != "" and name == fold(name), f"name must be folded: {name!r}"
    parts = []
    for char in name:
        if char == " ":
            parts.append(r"\s+")
        elif char in ACCENTED:
            parts.append(f"[{ACCENTED[char]}]")
        else:
            parts.append(re.escape(char))
    return "".join(parts)


class Anonymizer:
    def __init__(self, names: Iterable[str], pseudonyms: dict[str, str], rng: random.Random):
        assert all(isinstance(k, str) and isinstance(v, str) for k, v in pseudonyms.items())
        assert len(set(pseudonyms.values())) == len(pseudonyms), "pseudonyms must be unique"
        self.pseudonyms = pseudonyms  # Folded name or CPF digits -> synthetic value.
        self.rng = rng
        folded = {fold(name) for name in names}
        folded = sorted(
            (name for name in folded if len(re.findall(r"[a-z]+", name)) >= NAME_WORDS_MIN),
            key=len,
            reverse=True,
        )  # Longest first, so a full name wins over a shorter name inside it.
        alternatives = "|".join(name_pattern(name) for name in folded)
        self.names = re.compile(rf"(?<!\w)(?:{alternatives})(?!\w)", re.I) if folded else None

    def __call__(self, text: str) -> str:
        text = CPF_PATTERN.sub(self._swap_cpf, text)
        text = LABELED_CPF_PATTERN.sub(self._swap_labeled_cpf, text)
        text = EMAIL_PATTERN.sub(self._swap_email, text)
        text = PHONE_PATTERN.sub(lambda match: self._swap_digits(match.group()), text)
        text = self.names.sub(self._swap_name, text) if self.names else text
        synthetic_values = set(self.pseudonyms.values())
        valid_cpfs = (re.sub(r"\D", "", match.group()) for match in CPF_PATTERN.finditer(text))
        assert all(cpf in synthetic_values for cpf in valid_cpfs if is_cpf(cpf)), "a CPF was left"
        emails = (match.group() for match in EMAIL_PATTERN.finditer(text))
        assert all(email.casefold().endswith(EMAIL_DOMAIN) for email in emails), (
            "an e-mail was left"
        )
        return text

    def _swap_cpf(self, match: re.Match) -> str:
        original = match.group()
        digits = re.sub(r"\D", "", original)
        if not is_cpf(digits):
            return original  # Some other 11-digit number.
        synthetic = self._pseudonym(digits, self._new_cpf)
        assert is_cpf(synthetic) and synthetic != digits
        if "." in original:
            return f"{synthetic[:3]}.{synthetic[3:6]}.{synthetic[6:9]}-{synthetic[9:]}"
        return synthetic

    def _swap_labeled_cpf(self, match: re.Match) -> str:
        """Same length and punctuation, other digits; a valid CPF was already swapped above."""
        separator, original = match.groups()
        digits = re.sub(r"\D", "", original)
        if len(digits) not in LABELED_CPF_DIGITS:
            return match.group()
        return separator + self._swap_digits(original)

    def _swap_digits(self, original: str) -> str:
        """Same length and punctuation, other digits."""
        digits = re.sub(r"\D", "", original)
        if digits in self.pseudonyms.values():
            return original  # Already synthetic.
        synthetic = self._pseudonym(digits, lambda: self._new_digits(len(digits)))
        assert len(synthetic) == len(digits) and synthetic != digits
        synthetic_digits = iter(synthetic)
        swapped = re.sub(r"\d", lambda _: next(synthetic_digits), original)
        assert len(swapped) == len(original)
        return swapped

    def _swap_email(self, match: re.Match) -> str:
        original = match.group()
        if original.casefold().endswith(EMAIL_DOMAIN):
            return original  # Already synthetic.
        synthetic = self._pseudonym(original.casefold(), self._new_email)
        assert synthetic.endswith(EMAIL_DOMAIN)
        return synthetic.upper() if original.isupper() else synthetic

    def _swap_name(self, match: re.Match) -> str:
        original = match.group()
        synthetic = self._pseudonym(fold(original), self._new_name)
        assert fold(synthetic) != fold(original)
        return synthetic.upper() if original.isupper() else synthetic

    def _pseudonym(self, key: str, new: Callable[[], str]) -> str:
        assert key != ""
        if key not in self.pseudonyms:
            used = set(self.pseudonyms.values())
            for _ in range(PSEUDONYM_ATTEMPTS_MAX):
                value = new()
                if value not in used and fold(value) != key:
                    break
            else:
                raise RuntimeError(f"no unused pseudonym after {PSEUDONYM_ATTEMPTS_MAX} attempts")
            self.pseudonyms[key] = value
        assert self.pseudonyms[key] != key
        return self.pseudonyms[key]

    def _new_digits(self, length: int) -> str:
        assert 0 < length <= max(LABELED_CPF_DIGITS), length
        return "".join(self.rng.choices("0123456789", k=length))

    def _new_cpf(self) -> str:
        base = "".join(self.rng.choices("0123456789", k=9))
        cpf = base + cpf_check_digits(base)
        assert len(cpf) == 11
        return cpf

    def _new_email(self) -> str:
        local = ".".join(fold(self._new_name()).split()[:2])
        return f"{local}{self.rng.randrange(100)}@{EMAIL_DOMAIN}"

    def _new_name(self) -> str:
        return " ".join([self.rng.choice(FIRST_NAMES), *self.rng.sample(SURNAMES, 2)])
