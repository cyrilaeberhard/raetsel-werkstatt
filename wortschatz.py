"""Builds wortschatz.tsv: German words (3 to 8 letters, longer ones if they fit a letter wheel) that can be looked up in a dictionary and that a second source confirms.

    python3 wortschatz.py <folder>      # the folder holds the files below; README.md says where they come from

  raw-wiktextract-data.jsonl.gz             W  German Wiktionary (dictionary)
  kaikki.org-dictionary-German.jsonl.gz     E  German entries of the English Wiktionary (dictionary)
  regelwerk.pdf                             A  official word list, Rat für deutsche Rechtschreibung (dictionary)
  openthesaurus.txt                         O  OpenThesaurus (dictionary)
  de_CH_frami.dic/.aff, also de_DE, de_AT   H  spell checker Hunspell, without its free compounds
  woerter.txt, in this folder               G  german-wordlist

A word counts if two dictionaries have it, or one and the word list G, or W or E and the spell checker H.
Words in wortschatz-extra.txt (X) always count. OpenThesaurus alone needs both G and H: it also has made-up compounds. Names, abbreviations and old spellings never count.
wortschatz.tsv has the sources and base forms of every word; N there: also a name. Column «art»: what it is as a base form
(n noun, v verb, a adjective), or r for a form hardly used alone: only an imperative, a subjunctive or a dative with E (BELL, STÜNDE, WALDE).
aussortiert.tsv has the words of G that do not count.
Needs: pip install chunspell pypdf
"""
import argparse
import gzip
import json
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from gemeinsam import HIER, upper

WORT = re.compile(r"[A-ZÄÖÜ]{3,15}")
NACHSCHLAGEN = frozenset("WEAO")
TEILE = {"prefix", "suffix", "affix", "character", "interfix", "circumfix", "infix", "proverb", "symbol", "combining_form"}
NAMEN = {"Toponym", "Vorname", "Vorname m", "Vorname f", "Eigenname", "Eigenname m", "Eigenname f", "Eigenname n",
         "Straßenname", "Bauwerksname", "Ortsnamengrundwort"}
# Entries in a table of forms that are other words or no longer correct, not inflected forms.
KEINE_FORM = {"auxiliary", "obsolete", "abbreviation", "affective", "feminine", "masculine", "diminutive"}
FALL = {"nominative", "genitive", "dative", "accusative", "singular", "plural"}
VERALTET = {"obsolete", "archaic", "misspelling", "abbreviation", "initialism", "acronym", "dated-spelling", "nonstandard", "proscribed"}
# Verbs with I in the imperative: NIMM, not NEHM. Colloquial stems of these are in the sources, but not correct.
STARK = re.compile(r"(?:nehm|helf|werf|brech|(?:^|[^m])ess|geb|les|seh|sprech|sterb|treff|tret|werb|derb|mess|stech|stehl|fehl|berg|gelt|schelt|dresch|fecht|flecht)en$")
WORTART = {"noun": "n", "verb": "v", "adj": "a"}
MUNDART = {"colloquial", "regional", "dialectal"}  # variants such as NEHM for NIMM
ENDUNGEN = re.compile(r"(?:ST|EST)?E[NMRS]?$|ERE[NMRS]?$")


def passt(word: str) -> bool:
    """3 to 8 letters, or up to 15 with at most seven different ones, which a letter wheel has (VOLLEYBALL)."""
    return bool(WORT.fullmatch(word)) and (len(word) <= 8 or len(set(word)) <= 7)


def zeilen(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            if '"lang_code": "de"' in line:
                d = json.loads(line)
                if d.get("lang_code") == "de" and " " not in d["word"]:
                    yield d


def art(d: dict) -> str:
    """ok, form, name, nachname, abk, alt or teil for an entry of the German Wiktionary."""
    cats = {c.removesuffix(" (Deutsch)") for c in d.get("categories", [])}
    if d.get("pos") in TEILE:
        return "teil"
    if "Alte Schreibweise" in cats:
        return "alt"
    if "Nachname" in cats:
        return "nachname"
    if d.get("pos") == "name" or cats & NAMEN:
        return "name"
    if len(d["word"]) > 2 and d["word"].isupper():
        return "abk"  # FIFA
    if (d.get("pos") == "abbrev" or "Abkürzung" in cats) and not re.fullmatch(r"\w[a-zäöüß]*[aeiouäöü][a-zäöüß]*", d["word"]):
        return "abk"  # but ZIVI, SCHUPO and VORM are read as words
    return "form" if any(s.get("form_of") for s in d.get("senses", [])) else "ok"


def beugungen(d: dict):
    """Inflected forms from the table of an entry, without other words and names of the same table."""
    for f in d.get("forms", []):
        tags = set(f.get("tags", []))
        form = f.get("form") or ""
        if " " not in form and (not tags & KEINE_FORM or tags & FALL) and "auxiliary" not in tags:
            yield upper(form)


def wiktionary(path: Path) -> tuple[dict[str, set[str]], set[str], dict[str, set[str]], dict[str, set[str]]]:
    """Base forms for every word, the adjectives and participles, what else a spelling is (name, abk, alt …), and its parts of speech."""
    seiten: dict[str, str] = {}  # page > what its first entry is; a surname only if nothing else
    formen, tabelle, arten, adjektive = defaultdict(set), defaultdict(set), defaultdict(set), set()
    wortarten = defaultdict(set)
    for d in zeilen(path):
        wort, kind = d["word"], art(d)
        arten[upper(wort)].add(kind)
        if seiten.get(wort, "nachname") == "nachname":
            seiten[wort] = kind
        cats = " ".join(d.get("categories", []))
        if d.get("pos") == "adj" and kind == "ok" or "Partizip I" in cats:
            adjektive.add(upper(wort))
        if kind == "form":
            formen[wort].update(f["word"] for s in d["senses"] for f in s.get("form_of", []))
        elif kind == "ok":
            wortarten[upper(wort)].update(WORTART.get(d.get("pos"), ""))
            for form in beugungen(d):
                if passt(form):
                    tabelle[form].add(wort)
    basis, erste = defaultdict(set), defaultdict(set)
    for wort, kind in list(seiten.items()):
        gross = upper(wort)
        if not passt(gross):
            continue
        # Form of a word (WARZEN, even if a town comes first), or of a form of one (GRÖSSTEN > größte > groß)
        lemmas = {l for l in formen[wort] if seiten.get(l) == "ok" or any(seiten.get(x) == "ok" for x in formen[l] - {l, wort})}
        if kind == "ok":
            lemmas.add(wort)
        basis[gross].update(lemmas)
        erste[gross].add("ok" if lemmas else kind)
    for form, lemmas in tabelle.items():
        basis[form].update(l for l in lemmas if seiten[l] == "ok")
    # First of all a name, an abbreviation …: CHINA also is a bark, but nobody thinks of it.
    nur = {w: {"tabu"} for w, kinds in erste.items() if kinds <= {"name", "nachname", "abk", "teil", "alt"}}
    return {w: b for w, b in basis.items() if b}, adjektive, {**arten, **nur}, wortarten


def randform(wort: str, pos: str, sense: dict) -> bool:
    """Whether this meaning is only an imperative, a subjunctive or a dative with E."""
    tags = set(sense.get("tags", []))
    if not sense.get("form_of"):
        return False
    if pos == "verb":
        return bool(tags & {"imperative", "subjunctive", "subjunctive-i", "subjunctive-ii"} or tags >= {"colloquial", "first-person"})
    return pos == "noun" and "dative" in tags and "plural" not in tags and wort.endswith("e")


def wiktionary_englisch(path: Path) -> tuple[dict[str, set[str]], set[str], set[str], dict[str, set[str]]]:
    """Words and forms with a German entry in the English Wiktionary, with their base forms; its names; the forms hardly used alone; and the parts of speech."""
    found, namen, sonst, rand, wortarten = defaultdict(set), set(), set(), set(), defaultdict(set)
    for d in zeilen(path):
        gross = upper(d["word"])
        if d.get("pos") == "name":
            namen.add(gross)
        if not passt(gross) or d.get("pos") in TEILE | {"name", "abbrev"}:
            continue
        for s in d.get("senses", []):
            tags = set(s.get("tags", []))
            if not VERALTET & tags and not (s.get("alt_of") and tags & MUNDART):
                found[gross].update([f["word"] for f in s.get("form_of", [])] or [d["word"]])
                (rand if randform(d["word"], d.get("pos"), s) else sonst).add(gross)
                if not s.get("form_of"):
                    wortarten[gross].update(WORTART.get(d.get("pos"), ""))
    return {w: b for w, b in found.items() if b}, namen, rand - sonst, wortarten


def regelwerk(path: Path) -> set[str]:
    """Headwords of the official word list: what starts a line in its part II."""
    import pypdf

    pages = [p.extract_text() for p in pypdf.PdfReader(path).pages]
    start = next(i for i, p in enumerate(pages) if re.search(r"Wörterverzeichnis\s+a\s*/\s*A", p))
    text = re.sub(r"(\w)-\n([a-zäöüß])", r"\1\2", "\n".join(pages[start:]))
    return {upper(w) for w in re.findall(r"(?m)^(?:[^\W\d_]{3,}, )*([^\W\d_]{3,})(?![\wᴗ-])", text)}


def openthesaurus(path: Path) -> set[str]:
    """Single words, without those marked as English or outdated."""
    found = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        for term in [] if line.startswith("#") else line.split(";"):
            if not re.search(r"\([^)]*(?:engl|veraltet|Eigenname|Abkürzung)", term):
                found.add(upper(re.sub(r"\([^)]*\)", "", term)))
    return {w for w in found if passt(w)}


def hunspell_kennt(folder: Path, words: set[str]) -> set[str]:
    """Words of the Swiss, German or Austrian dictionary; without the compound rules, which accept TISCHHUND."""
    import hunspell

    with tempfile.TemporaryDirectory() as tmp:
        checker = []
        for land in ("CH", "DE", "AT"):
            aff = (folder / f"de_{land}_frami.aff").read_bytes()
            (Path(tmp) / f"{land}.aff").write_bytes(re.sub(rb"(?m)^COMPOUND(?:BEGIN|MIDDLE|END|MIN)\b.*$", b"", aff))
            (Path(tmp) / f"{land}.dic").write_bytes((folder / f"de_{land}_frami.dic").read_bytes())
            checker.append(hunspell.Hunspell(land, hunspell_data_dir=tmp))
        return {w for w in words if any(c.spell(s) for c in checker for s in (w.lower(), w.capitalize()))}


def handliste() -> set[str]:
    lines = (HIER / "wortschatz-extra.txt").read_text(encoding="utf-8").splitlines()
    return {upper(w) for l in lines if not l.startswith("#") for w in l.split()}


def adjektivform(word: str, adjektive: set[str]) -> str:
    """RÜGENDEN > RÜGEND: the adjective or participle behind a declined form, or ''."""
    return next((word[: m.start()] for m in ENDUNGEN.finditer(word) if word[: m.start()] in adjektive), "")


def falscher_imperativ(word: str, basis: set[str]) -> bool:
    return bool(basis) and all(STARK.search(b) and upper(b)[:-2] == word for b in basis)


def zaehlt(word: str, quellen: str, arten: set[str]) -> bool:
    """Whether the sources are enough; `arten`: what else the spelling or its base form is, such as a name."""
    if "X" in quellen:
        return True
    if "tabu" in arten:
        return False
    q = set(quellen)
    if "G" not in q and {"name", "nachname"} & arten and (len(word) > 3 or len(q & set("WEA")) < 2):
        return False  # HEGELS, but not HOF (G has no words of three letters)
    return len(q & NACHSCHLAGEN) >= 2 or bool(q & set("WEA")) and "G" in q or bool(q & set("WE")) and "H" in q or q >= set("OGH")


def belege(folder: Path) -> dict[str, tuple[str, tuple[str, ...], str, bool]]:
    """For every word: its sources as letters, its base forms, what it is (n, v, a, r), and whether it counts."""
    w, adjektive, arten, wortarten = wiktionary(folder / "raw-wiktextract-data.jsonl.gz")
    e, namen, rand, wortarten_e = wiktionary_englisch(folder / "kaikki.org-dictionary-German.jsonl.gz")
    a, o = regelwerk(folder / "regelwerk.pdf"), openthesaurus(folder / "openthesaurus.txt")
    g = set((HIER / "woerter.txt").read_text(encoding="utf-8").split())
    x = handliste()
    alle = {word for word in set(w) | set(e) | a | o | g | x if passt(word)}
    h = hunspell_kennt(folder, alle)
    result = {}
    for word in sorted(alle):
        basis = w.get(word, set()) | e.get(word, set())
        if not basis and word in g and word in h and (adj := adjektivform(word, adjektive)):
            basis, quellen = {adj.lower()}, "WGH"
        else:
            quellen = "".join(k for k, s in zip("WEAOGHX", (w, e, a, o, g, h, x)) if word in s)
        auch = set(arten.get(word, ())).union(*(arten.get(upper(b), set()) - {"tabu"} for b in basis))
        if namen & {word, *map(upper, basis)}:
            auch.add("name")
        gilt = zaehlt(word, quellen, auch) and not falscher_imperativ(word, basis)
        was = "".join(sorted(wortarten.get(word) or wortarten_e.get(word, ()))) or "r" * (word in rand)
        result[word] = (quellen + "N" * bool(auch & {"name", "nachname"}), tuple(sorted(basis)), was, gilt)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    if not folder.is_dir():
        sys.exit(f"Ordner fehlt: {folder}")
    rows = belege(folder)
    for name, kept in (("wortschatz", True), ("aussortiert", False)):
        lines = [f"{w}\t{q}\t{' '.join(b)}\t{was}\n" for w, (q, b, was, ok) in rows.items() if ok is kept and (ok or "G" in q)]
        (HIER / f"{name}.tsv").write_text("wort\tquellen\tgrundform\tart\n" + "".join(lines), encoding="utf-8")
        print(f"{name}.tsv: {len(lines)} Wörter")
