"""Shared helpers for the puzzle helpers: word lists, how common a word is, the block list."""
from functools import cache
from pathlib import Path

HIER = Path(__file__).resolve().parent


def upper(text: str) -> str:
    """Upper case the Swiss way, like `upper` in src/lib/spiele/index.ts."""
    return text.strip().upper().replace("ß", "SS").replace("ẞ", "SS")


@cache
def wortschatz() -> dict[str, list[str]]:
    """Every checked word (3 to 8 letters) with its base forms, from wortschatz.tsv (made by wortschatz.py)."""
    return {wort: [upper(b) for b in basis.split()] for wort, _, basis in _zeilen()}


def _zeilen() -> list[list[str]]:
    return [l.split("\t") for l in (HIER / "wortschatz.tsv").read_text(encoding="utf-8").splitlines()[1:]]


@cache
def eher_name() -> frozenset[str]:
    """Words that are also a name and that only one dictionary has as a word (HANS): no solutions."""
    return frozenset(wort for wort, quellen, _ in _zeilen() if "N" in quellen and len(set(quellen) & set("WEA")) < 2)


def woerter(kurz: int = 4, lang: int = 8) -> list[str]:
    """The checked words with this many letters."""
    return [w for w in wortschatz() if kurz <= len(w) <= lang]


@cache
def zipf(word: str, lang: str = "de") -> float:
    """How common a word is (0 = unknown, 3 = rare, 4 = everyday, 7 = 'der'). SS might be ß."""
    from wordfreq import zipf_frequency  # pip install wordfreq

    lower = word.lower()
    return max(zipf_frequency(lower, lang), zipf_frequency(lower.replace("ss", "ß"), lang))


@cache
def _sperrliste() -> tuple[frozenset[str], tuple[str, ...]]:
    lines = [upper(l) for l in (HIER / "sperrliste.txt").read_text(encoding="utf-8").splitlines()]
    lines = [l for l in lines if l and not l.startswith("#")]
    return frozenset(l for l in lines if not l.endswith("*")), tuple(l[:-1] for l in lines if l.endswith("*"))


@cache
def _freiliste() -> frozenset[str]:
    lines = (HIER / "freiliste.txt").read_text(encoding="utf-8").splitlines()
    return frozenset(upper(w) for l in lines if not l.startswith("#") for w in l.split())


def gesperrt(word: str) -> bool:
    """On sperrliste.txt, or clearly more English than German (GIRL, CASH, REVIEW) and not on freiliste.txt (OLIVE)."""
    exact, prefixes = _sperrliste()
    if word in exact or word.startswith(prefixes):
        return True
    return word not in _freiliste() and zipf(word, "en") - zipf(word) >= 0.8


def gaengig(words, min_zipf: float) -> list[str]:
    """The words common enough and not blocked."""
    return [w for w in words if zipf(w) >= min_zipf and not gesperrt(w) and w not in eher_name()]


def spalten(words: list[str], breite: int = 6) -> str:
    """Words in a few columns, for reading on screen."""
    width = max(map(len, words), default=0) + 2
    return "\n".join("".join(w.ljust(width) for w in words[i : i + breite]).rstrip() for i in range(0, len(words), breite))
