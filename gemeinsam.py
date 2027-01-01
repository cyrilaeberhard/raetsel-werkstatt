"""Shared helpers for the puzzle helpers: word lists, how common a word is, the block list."""
import re
from functools import cache
from pathlib import Path

HIER = Path(__file__).resolve().parent
LOESUNG = 2.7  # from here on most adults know a word
BONUS = 2.6  # the most a word can have that should stay a bonus word
# In a dictionary, but no fair answer for Wortraten or a crossword: looks like a form of another word, a name, or foreign.
KEINE_ANTWORT = set("BAYER URNER ZUGER SAUDI MARIN AALEN METAL FIRST MEDIA GRAND TERRA TRANS QUEEN CAUSA MILLE MINIM PINOT RAVEN SOWAS"
                    " ANBOT SPEIS WIESN SAGER BADER LEHEN SELEN ESTER CODEX "
                    "ASSEN WÄREN DENKE SPARE MELDE LEITE GUCKE FÜHRE MACHE TANKE ÜBERS GEÖLT KEHRE BACKE DREHE DRITT VIERT ZWEIT MANCH SOLCH WELCH WISCH".split())


def upper(text: str) -> str:
    """Upper case the Swiss way, like `upper` in src/lib/spiele/index.ts."""
    return text.strip().upper().replace("ß", "SS").replace("ẞ", "SS")


@cache
def wortschatz() -> dict[str, list[str]]:
    """Every checked word with its base forms, from wortschatz.tsv (made by wortschatz.py)."""
    return {wort: [upper(b) for b in basis.split()] for wort, _, basis, _ in _zeilen()}


def _zeilen() -> list[list[str]]:
    return [l.split("\t") for l in (HIER / "wortschatz.tsv").read_text(encoding="utf-8").splitlines()[1:]]


@cache
def eher_name() -> frozenset[str]:
    """Words that are also a name and that only one dictionary has as a word (HANS): no solutions."""
    return frozenset(wort for wort, quellen, _, _ in _zeilen()
                     if "N" in quellen and len(set(quellen) & set("WEA")) < 2 and wort not in _freiliste())


@cache
def _arten() -> dict[str, str]:
    return {wort: art for wort, _, _, art in _zeilen()}


def randform(word: str) -> bool:
    """Only an imperative, a subjunctive or a dative with E: BELL, STÜNDE, WALDE."""
    return _arten().get(word) == "r"


@cache
def grundform(word: str) -> bool:
    """Whether the word itself stands in a dictionary (HAUS), not only as a form of another (ORDNETE, TONNEN, GROSSE)."""
    art, bases = _arten().get(word, ""), wortschatz().get(word, [])
    if word in eher_name() or word in KEINE_ANTWORT or not art or art == "r":
        return False
    others = [b for b in bases if b != word and word.startswith(b)]
    declined = any("a" in _arten().get(b, "") and re.fullmatch("(ER|ST)?E[NMRS]?", word[len(b):]) and zipf(b) >= zipf(word) - 0.5 for b in others)
    plural = any("n" in _arten().get(b, "") and word[len(b):] in ("N", "EN") for b in others)
    if art == "v" and not word.endswith("N") or art == "n" and word[:-1] in bases and word.endswith("S") and zipf(word[:-1]) >= zipf(word) - 1:
        return False  # WIRST and BÜROS have an entry of their own
    if art == "v":  # TONNEN is a verb too, but nobody uses it: its own forms are rare
        return not (declined or plural) or zipf(word[:-2] + "T") >= zipf(word) - 2
    return "a" in art or not declined


def antworten() -> list[str]:
    """Words for Wortraten: five letters, no inflected forms, but IMMER and DURCH."""
    return [w for w in woerter(5, 5) if w not in KEINE_ANTWORT and (grundform(w) or wortschatz()[w] == [w])]


def woerter(kurz: int = 4, lang: int = 8) -> list[str]:
    """The checked words with this many letters."""
    return [w for w in wortschatz() if kurz <= len(w) <= lang]


@cache
def _schweiz() -> dict[str, float]:
    """How common the words are in Switzerland, from schweiz.tsv (made by schweiz.py)."""
    lines = (HIER / "schweiz.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return {wort: float(z) for wort, z, _ in (l.split("\t") for l in lines)}


def zipf(word: str) -> float:
    """How common a word is in Switzerland today (0 = unknown, 3 = rare, 4 = everyday, 7 = 'der')."""
    return _schweiz().get(word, 0.0) if word in wortschatz() else wordfreq(word)


@cache
def wordfreq(word: str, lang: str = "de") -> float:
    """How common a word is in all German-speaking countries, or in another language. SS might be ß."""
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
    return word not in _freiliste() and wordfreq(word, "en") - wordfreq(word) >= 0.8


def fremd(word: str) -> bool:
    """Looks more English than German, and is not on freiliste.txt."""
    return wordfreq(word, "en") - wordfreq(word) >= 0.5 and word not in _freiliste()


@cache
def _beste_form() -> dict[str, float]:
    """For a base form the frequency of its most common form, if that is no other word or name: BIENEN for BIENE, not BREMEN for BREME."""
    best: dict[str, float] = {}
    for form, bases in wortschatz().items():
        if len(set(bases)) == 1 and bases[0] != form and form not in eher_name() and not fremd(form) and not gesperrt(form):
            best[bases[0]] = max(best.get(bases[0], 0), zipf(form))
    return best


@cache
def bekannt(word: str) -> float:
    """How well known a word is, on the scale of `zipf`: from LOESUNG up a solution, below a bonus word.

    A base form is as well known as its most common form, a rarely written form (STAUNEST) one below its base form. Names stay bonus words,
    and so do forms hardly used alone below 4 and words that look English below 3.5: their frequency comes from elsewhere.
    """
    own, bases = zipf(word), wortschatz().get(word, [])
    if grundform(word) and not word.endswith("END"):  # who knows BIENEN knows BIENE; SINKENDEN says little about SINKEND
        own = max(own, min(own + 1, _beste_form().get(word, 0)))
    if own < 2 and bases and not any(map(gesperrt, bases)):
        own = max(own, min(BONUS, max(map(zipf, bases)) - 1))
    englisch = own < 3.5 and fremd(word) and max(map(zipf, bases), default=0) < 3.5
    if word in eher_name() or randform(word) and own < 4 or englisch:
        own = min(own, BONUS)
    return round(own, 1)  # as in daten.js


def gaengig(words, min_zipf: float) -> list[str]:
    """The words well known enough and not blocked."""
    return [w for w in words if bekannt(w) >= min_zipf and not gesperrt(w)]


def spalten(words: list[str], breite: int = 6) -> str:
    """Words in a few columns, for reading on screen."""
    width = max(map(len, words), default=0) + 2
    return "\n".join("".join(w.ljust(width) for w in words[i : i + breite]).rstrip() for i in range(0, len(words), breite))
