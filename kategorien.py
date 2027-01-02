"""Sorts all words into puzzle categories, from the German Wiktionary.

    curl -LO https://kaikki.org/dewiktionary/raw-wiktextract-data.jsonl.gz      # about 300 MB
    python3 kategorien.py raw-wiktextract-data.jsonl.gz                        # about a minute

Writes kategorien.js (for the web page: categories and their well-known words) and
woerter-kategorien.tsv (every word of wortschatz.tsv with base form, part of speech and categories).
Then run export.py: it uses the base forms.

auslese.tsv holds the verdict on each category (kind, name, mark 0 to 3, good words, bad words). The page shows
only marks 2 and 3 with their good words. Edit it by hand to add, change or drop a category.
"""
import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from gemeinsam import HIER, _sperrliste, woerter, zipf
from wiktionary import Eintrag, lesen, upper

# Kinds that go through auslese.tsv; the others follow from the letters or from Wiktionary's own labels.
GEPRUEFT = {"Oberbegriff", "Fachgebiet", "Vor …", "Nach …", "Synonyme", "Allgemeinwissen"}
MIN_ZIPF = 2.0  # words the web page shows
MIN_WOERTER = 4  # a group needs four
MIN_TITEL = 3.0  # nobody knows «Bahö» or «affrös»
TIEFE = 4  # Amsel > Singvogel > Vogel > Wirbeltier > Tier
# Too general to be a puzzle group.
VAGE = {upper(w) for w in """Art Ding Gegenstand Sache Objekt Begriff Bezeichnung Ausdruck Wort Substantiv Einheit
Element Teil Form Menge Gruppe Zustand Eigenschaft Handlung Tätigkeit Vorgang Bereich Gebiet System Konkretum
Abstraktum Etwas Entität Wesen Name Eigenname Ort Verbindung Mittel Stelle Struktur Prozess Verhältnis Aktion
Tun Ganzes Phänomen Bedeutung Typ Linguistik Sprachwissenschaft Grammatik Technik Chemie Deutscher Deutsche
Resultat Ergebnis Vorstellung Körper Material Lebewesen Mensch Person Mann Frau""".split()}
# Not on the page: groups that mostly give Nazi terms, and grammar too broad for a puzzle.
NICHT_ZEIGEN = {"Vor «rasse»", "Nach «Rasse»", "Nach «Rassen»", "Vor «rassen»", "Der-Wörter", "Die-Wörter", "Das-Wörter", "Verben", "Adjektive"}
TABU = re.compile("HOLOCAUST|SHOAH|ENDLÖSUNG|HAKENKREUZ|GASKAMMER|RASSENSCHANDE|FÜHRERBUNKER|HITLER|GESTAPO|KONZENTRATIONSLAGER"
                  "|VERGEWALTIG|KINDERSCHÄNDER|VÖLKERMORD|GENOZID|SELBSTMORD|SUIZID|KASTRATION|INZEST|PÄDOPHIL")
# On sperrliste.txt, as names are no solutions, but right in a hand-checked knowledge group: MONET is a painter.
NAMEN = set("""ALFA ANKE CURIE DART EINSTEIN ERIKA FLASH HESSE HORST HUBER IRONMAN JUNO LABELLO MAGGI MEIER MONET MONGOLEI MONGOLISCH MORDOR
MOSER MOSES NELL NISSAN PEGASUS PENNE PENNY ROLEX RUBENS SIENA TESLA TOTO VESPA WHATSAPP""".split())
VERSTECKT = {
    "ein Tier": "Affe Bär Igel Esel Hase Reh Hund Katze Maus Ratte Kuh Ochse Wal Hai Aal Elch Gans Ente Eule Rabe Specht Meise Wolf Fuchs Dachs Luchs Pferd Ziege Schaf Lamm Kamel Lama Biber Otter Laus Biene Wespe Käfer Spinne Uhu Star Amsel Adler Storch Tiger Löwe Puma Robbe Hecht Forelle Emu Gnu",
    "eine Farbe": "Rot Blau Grün Gelb Braun Grau Rosa Lila Weiss Schwarz Beige Orange Türkis",
    "eine Zahl": "Eins Zwei Drei Vier Fünf Sechs Sieben Acht Neun Zehn Elf Zwölf Null Hundert Tausend",
    "ein Körperteil": "Arm Bein Hand Fuss Kopf Hals Nase Ohr Auge Mund Lippe Zahn Kinn Stirn Knie Ferse Zehe Finger Daumen Bauch Rücken Brust Po Haar Haut Herz Leber Niere Lunge Magen Darm Milz Rippe",
    "ein Baum": "Eiche Buche Linde Tanne Fichte Föhre Birke Ulme Esche Erle Ahorn Pappel Weide Lärche Eibe Zeder Palme",
    "ein Metall": "Eisen Gold Silber Blei Zinn Zink Kupfer Nickel Chrom Stahl Messing Bronze Titan",
    "ein Getränk": "Tee Bier Wein Rum Gin Saft Milch Kaffee Sekt Most Kakao Wasser Sirup",
    "ein Fluss": "Rhein Aare Reuss Limmat Inn Elbe Oder Donau Main Mosel Weser Ruhr Isar Nil Po Themse Seine Rhone Tiber Saale Spree Ems Lech",
    "ein Land": "Schweiz Iran Irak Oman Mali Peru Kuba Chile Togo Tschad Niger Indien China Japan Polen Italien Spanien Kenia Ghana Laos Malta",
    "ein Monat": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
    "ein Familienmitglied": "Vater Mutter Sohn Tochter Bruder Schwester Onkel Tante Neffe Nichte Enkel Oma Opa Ahne Mama Papa",
    "ein Musikinstrument": "Geige Harfe Flöte Orgel Horn Trommel Pauke Laute Oboe Tuba Cello Gitarre Leier Gong Bass Zither",
    "ein Kleidungsstück": "Hut Hose Rock Hemd Schuh Socke Mantel Jacke Kleid Mütze Schal Kappe Stiefel Bluse Weste Slip",
    "ein Werkzeug": "Hammer Zange Säge Feile Bohrer Axt Beil Hobel Hebel Schere Meissel Spaten Schaufel",
}
VERSTECKT = {k: [upper(w) for w in v.split()] for k, v in VERSTECKT.items()}
ENDUNGEN = ["", "EN", "E", "N", "ER"]
BEUGUNG = "ESTEN ESTER ESTES ESTEM ESTE TESTET TETEN TEST ENDEN ENDER ENDES ENDE END ETEN ETET ETE EST TEN TET EREN ERES ERER NS ES EN EM ER ET TE ST E N S T".split()


@dataclass(frozen=True)
class Urteil:
    note: int
    gut: tuple[str, ...]
    raus: frozenset[str]


def gesperrt(word: str) -> bool:
    """Only sperrliste.txt and TABU: the entries are German for sure, no need to guess English words."""
    exact, prefixes = _sperrliste()
    return word in exact or word.startswith(prefixes) or bool(TABU.search(word))


def grundform_raten(word: str, bekannt: set[str]) -> str:
    """Base form of a word that is not in Wiktionary: KEGLERS > KEGLER, STÄUBERT > STÄUBERN."""
    for ending in BEUGUNG:
        stem = word.removesuffix(ending)
        if stem != word and len(stem) >= 3:
            for added in ENDUNGEN:
                if stem + added in bekannt:
                    return stem + added
    return next((word + added for added in ("EN", "N") if word + added in bekannt), "")


def _aufstieg(basis: list[Eintrag]) -> dict[str, set[str]]:
    """Noun > the hypernyms that hold whichever meaning is meant. GESCHOSS (bullet or storey) passes on nothing,
    so ERDGESCHOSS does not become a Waffe."""
    je_name = defaultdict(list)
    for e in basis:
        if e.art == "Substantiv":
            sinne = defaultdict(set)
            for name, numbers in e.ober:
                for n in numbers:
                    sinne[n].add(name)
            je_name[e.name] += [sinne.get(n, set()) for n in range(1, e.bedeutungen + 1)]
    return {name: set.intersection(*senses) if senses else set() for name, senses in je_name.items()}


def oberbegriffe(basis: list[Eintrag], nur_erste: bool = False) -> dict[tuple[str, str], set[str]]:
    """Hypernyms turned around, plus the hyponyms the category's own entry lists.
    `nur_erste`: only by the main meaning of the word itself (AMSEL is a Vogel, KETTE is not)."""
    auf = _aufstieg(basis)
    found = defaultdict(set)
    for e in basis:
        if e.art not in ("Substantiv", "Name"):
            continue
        level, seen = {name for name, sinne in e.ober if name in auf and (1 in sinne or not nur_erste)}, set()
        for _ in range(TIEFE):
            seen |= level
            level = {name for up in level for name in auf[up] if name in auf} - seen
        for name in seen:
            if upper(name) not in VAGE and upper(name) != e.wort:
                found["Oberbegriff", name].add(e.wort)
        if e.art == "Substantiv" and e.wort not in VAGE:
            found["Oberbegriff", e.name] |= {upper(name) for name, sinne in e.unter if 1 in sinne and name in auf} - {e.wort}
    return found


def _zusammengesetzt(e: Eintrag, b: str) -> bool:
    """Wiktionary says so: KONVERSION is no compound of KON and VERSION, SALZBURGER none of BURGER."""
    if not e.aufbau:
        return True
    return bool(re.search(r"kompositum|zusammensetzung|zusammengesetzt", e.aufbau, re.I)) and b in re.findall(r"\w+", upper(e.aufbau))


def zusammensetzungen(basis: list[Eintrag]) -> dict[tuple[str, str], set[str]]:
    """BLUMENKOHL goes to «Vor kohl» (BLUMEN) and «Nach Blumen» (KOHL)."""
    nouns = {e.wort: e for e in basis if e.art == "Substantiv" and not e.vulgaer}
    vorne = {w: e.name for w, e in nouns.items()}
    vorne |= {p: p.capitalize() for e in nouns.values() for p in e.plural if p not in vorne and p.isalpha()}
    vorne |= {e.wort: e.name for e in basis if e.art in ("Adjektiv", "Zahlwort") and e.wort not in vorne}
    found = defaultdict(set)
    for word, e in nouns.items():
        if zipf(word) < MIN_ZIPF or len(e.trennung) < 2 or "".join(e.trennung) != word:
            continue
        for i in range(1, len(e.trennung)):
            a, b = "".join(e.trennung[:i]), "".join(e.trennung[i:])
            # Both halves well known, or it is a chance split like VER-SEHEN.
            if min(len(a), len(b)) >= 3 and a in vorne and b in nouns and min(zipf(a), zipf(b)) >= 3 and _zusammengesetzt(e, b):
                found["Vor …", f"Vor «{b.lower()}»"].add(a)
                found["Nach …", f"Nach «{vorne[a]}»"].add(b)
    return found


def bedeutung(basis: list[Eintrag]) -> dict[tuple[str, str], set[str]]:
    """Fields, origin, style and grammar as Wiktionary gives them, and synonyms."""
    found = defaultdict(set)
    orte = {e.wort for e in basis if "Orte und Länder" in e.grammatik}
    for e in basis:
        for art, names in (("Fachgebiet", e.fach), ("Stil und Region", e.stil), ("Wortart", e.grammatik)):
            for name in names:
                found[art, name].add(e.wort)
        if e.herkunft:
            found["Herkunft", f"Aus dem {e.herkunft}"].add(e.wort)
        if e.art in ("Verb", "Adjektiv"):
            found["Wortart", e.art + ("en" if e.art == "Verb" else "e")].add(e.wort)
        if e.art == "Substantiv" and e.wort in e.plural:
            found["Wortart", "Einzahl gleich Mehrzahl"].add(e.wort)
        if e.bedeutungen >= 5 and e.art == "Substantiv":
            found["Wortspiel", "Viele Bedeutungen (Teekesselchen)"].add(e.wort)
        # Place names here only say where a synonym is used.
        for synonym in {upper(s) for s in e.synonyme} - orte:
            found["Synonyme", f"Andere Wörter für «{e.name}»"].add(synonym)
    return found


def wortspiele(word: str, alle: set[str], anagramme: dict[str, set[str]]) -> set[str]:
    """What the letters alone tell. `alle`: words that count as another word."""
    found = set()
    back = word[::-1]
    if back == word:
        found.add("Palindrom")
    elif back in alle:
        found.add("Rückwärts ein anderes Wort")
    if len(anagramme.get("".join(sorted(word)), set()) - {word, back}) >= 1:
        found.add("Anagramm eines anderen Wortes")
    if word[1:] in alle and len(word) >= 5:
        found.add("Ohne ersten Buchstaben ein anderes Wort")
    if word[:-1] in alle and len(word) >= 5:
        found.add("Ohne letzten Buchstaben ein anderes Wort")
    vowels = re.findall("[AEIOUÄÖÜ]", word)
    if len(vowels) >= 3 and len(set(vowels)) == 1:
        found.add(f"Einziger Vokal ist {vowels[0]}")
    if len(vowels) == 1 and len(word) >= 7:
        found.add("Lang, aber nur ein Vokal")
    if set("AEIOU") <= set(word):
        found.add("Alle fünf Vokale")
    if len(re.findall(r"([A-ZÄÖÜ])\1", word)) >= 2:
        found.add("Zwei Doppelbuchstaben")
    if len(word) >= 5 and word[:2] == word[-2:]:
        found.add("Anfang gleich Ende (zwei Buchstaben)")
    if len(word) >= 9 and len(set(word)) == len(word):
        found.add("Lang, kein Buchstabe doppelt")
    if len(word) >= 5 and "".join(sorted(word)) == word:
        found.add("Buchstaben in ABC-Reihenfolge")
    if len(word) % 2 == 0 and word[: len(word) // 2] == word[len(word) // 2 :]:
        found.add("Doppeltes Wort")
    for what, hidden in VERSTECKT.items():
        if any(h in word and h != word and len(h) >= 3 for h in hidden):
            found.add(f"Darin steckt {what}")
    return found


def alle_kategorien(basis: list[Eintrag]) -> dict[tuple[str, str], set[str]]:
    found = {**oberbegriffe(basis), **zusammensetzungen(basis), **bedeutung(basis)}
    names = {e.wort for e in basis if e.art == "Name" and any("Vornamen" in g for g in e.grammatik)}
    found["Wortspiel", "Auch ein Vorname"] = names & {e.wort for e in basis if e.art not in ("Name", "Sonstiges")}
    known = {e.wort for e in basis if e.art not in ("Name", "Abkürzung") and zipf(e.wort) >= 3}
    anagramme = defaultdict(set)
    for w in known:
        anagramme["".join(sorted(w))].add(w)
    for w in {e.wort for e in basis if e.art not in ("Name", "Abkürzung")}:
        for name in wortspiele(w, known, anagramme):
            found.setdefault(("Wortspiel", name), set()).add(w)
    return found


def verraten(name: str, word: str) -> bool:
    """HAUSTÜR in «Tür» gives the group away."""
    return upper(name) in word


def bekannter_titel(art: str, name: str) -> bool:
    if art not in ("Oberbegriff", "Synonyme"):
        return True
    title = re.sub(r"^Andere Wörter für «|»$", "", name)
    return zipf(upper(title)) >= MIN_TITEL


def auslese_lesen(text: str) -> dict[tuple[str, str], Urteil]:
    verdicts = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 5 or parts[2] not in ("0", "1", "2", "3"):
            raise ValueError(f"auslese.tsv, Zeile {number}: braucht Art, Name, Note 0 bis 3, gute Wörter, schlechte Wörter")
        art, name, note, gut, raus = parts
        verdicts[art, name] = Urteil(int(note), tuple(gut.split()), frozenset(raus.split()))
    return verdicts


def anwenden(kategorien: dict, auslese: dict) -> dict[tuple[str, str], set[str]]:
    """All categories without those marked 0 and without the bad words; hand-made ones added."""
    kept = {k: words - auslese[k].raus if k in auslese else words for k, words in kategorien.items() if k not in auslese or auslese[k].note}
    return kept | {k: set(u.gut) | kept.get(k, set()) for k, u in auslese.items() if u.note}


def fuer_seite(kategorien: dict, tabu: set[str], typisch: dict) -> dict[tuple[str, str], list[str]]:
    """Categories with at least four known, harmless words:
    those in `typisch` first, then by how common they are."""
    page = {}
    for (art, name), words in kategorien.items():
        ok = [w for w in words if re.fullmatch("[A-ZÄÖÜ]{2,15}", w) and zipf(w) >= MIN_ZIPF and w not in tabu and not gesperrt(w)
              and not (art == "Oberbegriff" and verraten(name, w))]
        if len(ok) >= MIN_WOERTER and name not in NICHT_ZEIGEN and bekannter_titel(art, name) and upper(name) not in tabu and not gesperrt(upper(name)):
            page[art, name] = sorted(ok, key=lambda w: (w not in typisch.get((art, name), ()), -zipf(w), w))
    return page


def zuordnen(words: list[str], entries: list[Eintrag], kategorien: dict) -> list[tuple[str, str, str, str]]:
    """For every word: base forms, parts of speech, categories (its own and those of its base forms)."""
    je_wort = defaultdict(set)
    for (art, name), members in kategorien.items():
        for w in members:
            je_wort[w].add(name if art not in ("Oberbegriff", "Fachgebiet") else f"{art}: {name}")
    formen, arten = defaultdict(set), defaultdict(set)
    for e in entries:
        arten[e.wort].add(e.art)
        formen[e.wort].update(e.formen_von or (e.wort,))
        for p in e.plural:
            formen[p].add(e.wort)
            arten[p].add(e.art)
    basis = {e.wort for e in entries if not e.formen_von}
    rows = []
    for w in words:
        bases = formen.get(w) or {b for b in [grundform_raten(w, basis)] if b}
        kinds = arten.get(w) or {a for b in bases for a in arten[b]}
        cats = set().union(je_wort.get(w, set()), *(je_wort.get(b, set()) for b in bases))
        rows.append((w, " ".join(sorted(bases)), " ".join(sorted(kinds)) or "Unbekannt", "; ".join(sorted(cats))))
    return rows


def schreiben(entries: list[Eintrag]) -> None:
    basis = [e for e in entries if not e.formen_von]
    auslese = auslese_lesen((HIER / "auslese.tsv").read_text(encoding="utf-8"))
    alle = alle_kategorien(basis)
    page = fuer_seite(alle, {e.wort for e in basis if e.vulgaer}, oberbegriffe(basis, nur_erste=True))
    offen = {k: words for k, words in page.items() if k not in auslese and k[0] in GEPRUEFT}
    (HIER / "ungeprueft.tsv").write_text("".join(f"{art}\t{name}\t{' '.join(words)}\n" for (art, name), words in offen.items()), encoding="utf-8")
    page = {k: (2, words) for k, words in page.items() if k[0] not in GEPRUEFT}
    page |= {k: (u.note, [w for w in u.gut if not gesperrt(w) or k[0] == "Allgemeinwissen" and w in NAMEN]) for k, u in auslese.items() if u.note >= 2}
    page = {k: v for k, v in page.items() if len(v[1]) >= MIN_WOERTER}
    kategorien = anwenden(alle, auslese)
    lines = "\n".join(f"{art}|{name}|{note}|{' '.join(words)}" for (art, name), (note, words) in sorted(page.items()))
    if "`" in lines or "\\" in lines or "$" in lines:
        raise ValueError("Zeichen in den Daten, das kategorien.js kaputt macht")
    (HIER / "kategorien.js").write_text(
        "// Generated by kategorien.py from de.wiktionary.org (via kaikki.org), CC BY-SA 4.0. Do not edit by hand.\n"
        f"export const KATEGORIEN = `{lines}`\n", encoding="utf-8")
    rows = zuordnen(woerter(), entries, kategorien)
    (HIER / "woerter-kategorien.tsv").write_text(
        "wort\tgrundform\twortart\tkategorien\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    print(f"kategorien.js: {len(page)} Kategorien, {len({w for _, ws in page.values() for w in ws})} Wörter, {len(offen)} ungeprüfte weggelassen (ungeprueft.tsv)")
    print(f"woerter-kategorien.tsv: {len(rows)} Wörter, {sum(bool(r[3]) for r in rows)} mit Kategorie, {sum(not r[1] for r in rows)} ohne Eintrag")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("wiktionary", type=Path, help="raw-wiktextract-data.jsonl.gz")
    args = parser.parse_args()
    if not args.wiktionary.is_file():
        sys.exit(f"Datei fehlt: {args.wiktionary}")
    schreiben(lesen(args.wiktionary))
