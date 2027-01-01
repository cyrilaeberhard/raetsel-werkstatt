"""Buchstabenrad: finds the words for your seven letters, or suggests letter sets.

    python3 buchstabenrad.py E NRSTAL     # Mitte E, aussen N R S T A L
    python3 buchstabenrad.py KLEINER     # ein Wort mit 7 verschiedenen Buchstaben: welche Mitte wie viele gibt
    python3 buchstabenrad.py             # 5 Vorschläge

Copy «Mitte», «Aussen» and the «Lösungen» into the admin form. «Vielleicht» are rarer words that
are not in the list: add the ones a reader might know, else players type them and get «Nicht in der Wortliste».
"""
import argparse
import random
from functools import cache

from gemeinsam import LOESUNG, bekannt, gaengig, gesperrt, spalten, upper, woerter


@cache
def alle() -> tuple[str, ...]:
    return tuple(woerter(4, 15))


def passend(center: str, letters: str) -> list[str]:
    return [w for w in alle() if center in w and set(w) <= set(letters) and not gesperrt(w)]


def rad(center: str, outer: str, min_zipf: float = LOESUNG) -> dict:
    """Solutions (common enough), the rarer 'maybe' words, and the words using all seven letters."""
    center, outer = upper(center), upper(outer)
    if len(center) != 1 or len(outer) != 6 or len(set(center + outer)) != 7:
        raise ValueError("Es braucht 1 Buchstaben in der Mitte und 6 verschiedene aussen.")
    fitting = passend(center, center + outer)
    words = sorted(w for w in fitting if bekannt(w) >= min_zipf)
    return {
        "center": center,
        "outer": outer,
        "words": words,
        "maybe": sorted(w for w in fitting if 2.0 <= bekannt(w) < min_zipf),
        "full": [w for w in words if set(w) == set(center + outer)],
    }


def anzahl(center: str, letters: str, min_zipf: float) -> int:
    return sum(bekannt(w) >= min_zipf for w in passend(center, letters))


def mitten(word: str, min_zipf: float = LOESUNG) -> list[dict]:
    """For a word with seven different letters: how many solutions each center gives."""
    letters = "".join(dict.fromkeys(upper(word)))
    if len(letters) != 7:
        raise ValueError(f"{upper(word)} hat {len(letters)} verschiedene Buchstaben, es braucht 7.")
    return [{"center": c, "outer": letters.replace(c, ""), "count": anzahl(c, letters, min_zipf)} for c in letters]


def vorschlaege(n: int = 5, min_zipf: float = LOESUNG, seed: int | None = None) -> list[dict]:
    """Letters of a common word with exactly seven different ones, a center giving 15 to 60 words."""
    rng = random.Random(seed)
    seeds = gaengig([w for w in alle() if len(set(w)) == 7], 3.5)
    rng.shuffle(seeds)
    found = []
    for word in seeds:
        letters = "".join(dict.fromkeys(word))
        centers = [c for c in letters if 15 <= anzahl(c, letters, min_zipf) <= 60]
        if centers:
            center = rng.choice(centers)
            found.append({"from": word, **rad(center, letters.replace(center, ""), min_zipf)})
        if len(found) == n:
            break
    return found


def zeige(r: dict) -> None:
    print(f"Mitte:  {r['center']}\nAussen: {r['outer']}\nLösungen ({len(r['words'])}, alle sieben Buchstaben: {', '.join(r['full']) or 'keins'}):")
    print("\n".join(r["words"]))
    if r["maybe"]:
        print(f"\nVielleicht ({len(r['maybe'])}):\n{spalten(r['maybe'])}")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("buchstaben", nargs="*", help="MITTE AUSSEN, oder ein Wort, oder nichts")
    parser.add_argument("--min-zipf", type=float, default=LOESUNG, help="ab wie gängig ein Wort in die Lösungen kommt (Standard 2.7)")
    parser.add_argument("--vorschlaege", type=int, default=5)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    try:
        if len(args.buchstaben) == 2:
            zeige(rad(*args.buchstaben, args.min_zipf))
        elif len(args.buchstaben) == 1:
            for m in mitten(args.buchstaben[0], args.min_zipf):
                print(f"Mitte {m['center']}: {m['count']:3} Lösungen   ->  python3 buchstabenrad.py {m['center']} {m['outer']}")
        else:
            for r in vorschlaege(args.vorschlaege, args.min_zipf, args.seed):
                print(f"=== aus {r['from']} ===")
                zeige(r)
    except ValueError as error:
        raise SystemExit(error)
