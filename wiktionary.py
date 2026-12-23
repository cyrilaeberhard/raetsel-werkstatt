"""Reads the German Wiktionary extract and turns it into plain entries for kategorien.py.

Source: https://kaikki.org/dewiktionary/ (from de.wiktionary.org, CC BY-SA 4.0).
"""
import gzip
import json
import re
from dataclasses import dataclass
from pathlib import Path

from gemeinsam import upper

LETTERS = re.compile(r"[A-ZÄÖÜ]{3,15}")

# Topics come in English from the extract, everything else is kept only if it is listed here.
FACH = {
    "medicine": "Medizin", "linguistics": "Sprachwissenschaft", "botany": "Botanik", "sports": "Sport",
    "biology": "Biologie", "technology": "Technik", "chemistry": "Chemie", "zoology": "Zoologie",
    "economics": "Wirtschaft", "food": "Essen und Trinken", "military": "Militär", "politics": "Politik",
    "religion": "Religion", "mathematics": "Mathematik", "anatomy": "Anatomie", "architecture": "Architektur",
    "law": "Recht", "computing": "Computer", "viticulture": "Weinbau", "astronomy": "Astronomie",
    "geology": "Geologie", "philosophy": "Philosophie", "psychology": "Psychologie",
    "agriculture": "Landwirtschaft", "history": "Geschichte", "construction": "Bauwesen",
    "ornithology": "Vogelkunde", "Christianity": "Christentum", "literature": "Literatur",
    "electrical-engineering": "Elektrotechnik", "meteorology": "Wetter", "arts": "Kunst",
    "mythology": "Mythologie", "football": "Fussball", "clothing": "Kleidung", "grammar": "Grammatik",
    "ecology": "Ökologie", "card-games": "Kartenspiele", "Internet": "Internet", "navy": "Marine",
    "tools": "Werkzeuge", "seafaring": "Seefahrt", "nautical": "Seefahrt", "electronics": "Elektronik",
    "textiles": "Textilien", "weaponry": "Waffen", "physics": "Physik", "geometry": "Geometrie",
    "geography": "Geografie", "finance": "Finanzen", "EDV": "Computer", "Jägersprache": "Jägersprache",
    "Jagd": "Jägersprache", "Seemannssprache": "Seefahrt", "Schifffahrt": "Seefahrt", "Segeln": "Seefahrt",
    "Geographie": "Geografie", "Rechtswesen": "Recht", "Rechtssprache": "Recht", "Strafrecht": "Recht",
    "Militärwesen": "Militär", "Bundeswehr": "Militär", "Lebensmittel": "Essen und Trinken",
    "Nahrungsmittel": "Essen und Trinken", "Kochkunst": "Kochen", "Küche": "Kochen", "Gastronomie": "Kochen",
    "Backkunst": "Backen", "Mykologie": "Pilzkunde", "Entomologie": "Insektenkunde", "Ichthyologie": "Fischkunde",
    "Druckwesen": "Buchdruck", "Typografie": "Buchdruck", "Typographie": "Buchdruck", "Straßenverkehr": "Verkehr",
    "Verkehrswesen": "Verkehr", "Eisenbahnwesen": "Eisenbahn", "Bankwesen": "Finanzen", "Finanzen": "Finanzen",
    "Börse": "Börse", "Börsenwesen": "Börse", "Bildungswesen": "Schule", "Schulwesen": "Schule",
    "Schule": "Schule", "Schülersprache": "Schule", "Bergmannssprache": "Bergbau", "Flugwesen": "Luftfahrt",
    "Reiten": "Pferdesport", "Tiermedizin": "Tiermedizin", "Veterinärmedizin": "Tiermedizin",
    "Fernsehen": "Fernsehen und Radio", "Rundfunk": "Fernsehen und Radio", "Fastnacht": "Fasnacht",
    "Fasching": "Fasnacht", "Karneval": "Fasnacht", "Golfsport": "Golf",
    **{name: name for name in """Musik Katholizismus Schach Theologie Soziologie Laufsport Literaturwissenschaft Bergbau
    Theater Handwerk Beruf Luftfahrt Biochemie Film Verkehr Mineralogie Fotografie Genetik Physiologie Statistik
    Zahnmedizin Handel Optik DDR Islam Judentum Buddhismus Hinduismus Logik Antike Eisenbahn Rhetorik Kunstgeschichte
    Forstwirtschaft Postwesen Umwelt Bibel Heraldik Metrik Tennis Archäologie Mode Philatelie Numismatik Tanz Gartenbau
    Golf Mittelalter Psychiatrie Motorsport Paläontologie Malerei Pädagogik Mechanik Fitness Medien Boxen Kochen
    Kunsthandwerk Raumfahrt Leichtathletik Kirche Astrologie Esoterik Klimatologie Skisport Liturgie Ethnologie Turnen
    Journalismus Basketball Kosmetik Tierzucht Radsport Fischerei Energie Haushalt Marketing Polizei Spiel Brauchtum
    Akustik Schneiderei Schiffbau Kampfsport Bergsteigen Eishockey Fechten Pferdesport Jugendsprache Kindersprache
    Kernphysik Hydrologie Gerberei Pharmakologie""".split()},
}
STIL = {
    "colloquial": "Umgangssprachlich", "outdated": "Veraltet", "archaic": "Veraltet", "historical": "Historisch",
    "Austrian German": "Österreichisch", "Swiss Standard German": "Schweizerisch", "literary": "Gehoben",
    "gehoben": "Gehoben", "humorous": "Scherzhaft", "jocular": "Scherzhaft", "North German": "Norddeutsch",
    "Bavarian": "Bairisch", "South German": "Süddeutsch", "South-German": "Süddeutsch", "poetic": "Dichterisch",
    "derogatory": "Abwertend", "diminutive": "Verkleinerungsform",
}
GRAMMATIK = {
    "Singularetantum": "Nur in der Einzahl", "Pluraletantum": "Nur in der Mehrzahl", "Adverb": "Adverbien",
    "Abkürzung": "Abkürzungen", "Vorname m": "Vornamen (männlich)", "Vorname f": "Vornamen (weiblich)",
    "Substantiv zwei Genera": "Zwei Artikel möglich", "Substantiv drei Genera": "Zwei Artikel möglich",
    "Interjektion": "Ausrufe", "Göttername": "Götter", "Numerale": "Zahlwörter", "Präposition": "Präpositionen",
    "Konjunktion": "Bindewörter", "Subjunktion": "Bindewörter", "Toponym": "Orte und Länder", "Nachname": "Nachnamen",
    "Bauwerksname": "Bauwerke", "Onomatopoetikum": "Lautmalerei",
    "Substantiv m": "Der-Wörter", "Substantiv f": "Die-Wörter", "Substantiv n": "Das-Wörter",
}
SPRACHEN = {
    "französisch": "Französischen", "lateinisch": "Lateinischen", "englisch": "Englischen",
    "italienisch": "Italienischen", "griechisch": "Griechischen", "altgriechisch": "Griechischen",
    "niederländisch": "Niederländischen", "mittelniederländisch": "Niederländischen", "spanisch": "Spanischen",
    "arabisch": "Arabischen", "hebräisch": "Hebräischen", "russisch": "Russischen", "japanisch": "Japanischen",
    "türkisch": "Türkischen", "jiddisch": "Jiddischen", "tschechisch": "Tschechischen", "polnisch": "Polnischen",
    "portugiesisch": "Portugiesischen", "persisch": "Persischen", "schwedisch": "Schwedischen",
    "norwegisch": "Norwegischen", "ungarisch": "Ungarischen", "chinesisch": "Chinesischen",
    "sanskritisch": "Sanskrit", "isländisch": "Isländischen", "finnisch": "Finnischen", "mittellateinisch": "Lateinischen",
    "spätlateinisch": "Lateinischen", "neulateinisch": "Lateinischen", "kirchenlateinisch": "Lateinischen",
    "altfranzösisch": "Französischen", "mittelfranzösisch": "Französischen",
}
HERKUNFT = re.compile(r"(?:aus dem|von|aus|vom|über das|auf|zu)\s+(?:gleichbedeutend\w*\s+)?(?:dem\s+)?(\w+?isch)(?:en|em|e|er)?\b", re.I)
ERBWORT = re.compile(r"althochdeutsch|mittelhochdeutsch|(?:ur)?germanisch|kompositum|Ableitung", re.I)
WORTART = {"noun": "Substantiv", "verb": "Verb", "adj": "Adjektiv", "name": "Name", "adv": "Adverb", "abbrev": "Abkürzung", "num": "Zahlwort"}


@dataclass(frozen=True)
class Eintrag:
    wort: str
    name: str  # as written, for category names
    art: str
    formen_von: tuple[str, ...]
    ober: tuple[tuple[str, frozenset[int]], ...]  # hypernym, for which meanings
    unter: tuple[tuple[str, frozenset[int]], ...]  # hyponym, for which meanings
    synonyme: tuple[str, ...]
    fach: frozenset[str]
    stil: frozenset[str]
    grammatik: frozenset[str]
    herkunft: str
    trennung: tuple[str, ...]
    aufbau: str  # etymology text
    plural: frozenset[str]
    bedeutungen: int
    vulgaer: bool


def _herkunft(texts: list[str]) -> str:
    """The language a loanword came from directly; inherited words, compounds and derivations have none."""
    text = texts[0] if texts else ""
    if ERBWORT.search(text):
        return ""
    found = (SPRACHEN.get(m.lower()) for m in HERKUNFT.findall(text))
    return next((f for f in found if f), "")


def _sinne(item: dict) -> frozenset[int]:
    """Meanings an item belongs to: "1, 3" or "1–3"; without a number the first."""
    found = set()
    for a, b in re.findall(r"(\d+)[a-z]?(?:\s*[-–]\s*(\d+))?", item.get("sense_index", "")):
        found |= set(range(int(a), min(int(b or a), int(a) + 20) + 1))
    return frozenset(found or {1})


def _relation(d: dict, key: str) -> tuple[tuple[str, frozenset[int]], ...]:
    return tuple((h["word"], _sinne(h)) for h in d.get(key, []))


def eintrag(d: dict) -> Eintrag | None:
    wort = upper(d["word"])
    if not LETTERS.fullmatch(wort) or d.get("pos") in ("prefix", "suffix", "affix", "character", "phrase"):
        return None
    senses = d.get("senses", [])
    cats = {c.removesuffix(" (Deutsch)") for c in d.get("categories", [])}
    raw = {p.strip() for s in senses for x in s.get("raw_tags", []) for p in x.split(",")}
    tags = {t for s in senses for t in s.get("tags", [])}
    # A word counts for a style only if its first meaning has it, a field if any meaning does.
    first = set(senses[0].get("tags", [])) if senses else set()
    form_of = tuple(dict.fromkeys(upper(f["word"]) for s in senses for f in s.get("form_of", [])))
    if "Alte Schreibweise" in cats and not form_of:
        return None
    topics = {t for s in senses for t in s.get("topics", [])} | raw | tags
    return Eintrag(
        wort=wort,
        name=d["word"],
        art=WORTART.get(d.get("pos"), "Sonstiges"),
        formen_von=form_of,
        ober=_relation(d, "hypernyms"),
        unter=_relation(d, "hyponyms"),
        synonyme=tuple(h["word"] for h in d.get("synonyms", []) if 1 in _sinne(h)),
        fach=frozenset(FACH[t] for t in topics if FACH.get(t)),
        stil=frozenset(STIL[t] for t in first if t in STIL),
        grammatik=frozenset(GRAMMATIK[c] for c in cats if c in GRAMMATIK),
        herkunft=_herkunft(d.get("etymology_texts", [])),
        trennung=tuple(upper(p) for h in d.get("hyphenations", [])[:1] for p in h.get("parts", [])),
        aufbau=" ".join(d.get("etymology_texts", [])[:2]),
        plural=frozenset(upper(f["form"]) for f in d.get("forms", []) if f.get("form") and {"nominative", "plural"} <= set(f.get("tags", []))),
        bedeutungen=len(senses),
        vulgaer=bool(first & {"vulgar", "impolite"}) or "Schimpfwort" in raw,
    )


def lesen(path: Path) -> list[Eintrag]:
    entries = []
    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            if '"lang_code": "de"' in line:
                d = json.loads(line)
                if d.get("lang_code") == "de" and (e := eintrag(d)):
                    entries.append(e)
    return entries
