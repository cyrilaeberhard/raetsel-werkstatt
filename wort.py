"""Wortraten: suggests common five-letter words. Keep the good ones and paste them into
Admin > Rätsel > Wortraten > «Liste eintragen» (one word per line, one day each).

    python3 wort.py            # 30 suggestions
    python3 wort.py 60 --min-zipf 4.2 --ohne schon-benutzt.txt
"""
import argparse
import random

from gemeinsam import gaengig, upper, woerter


def vorschlaege(anzahl: int = 30, min_zipf: float = 3.8, ohne=(), seed: int | None = None) -> list[str]:
    used = {upper(w) for w in ohne}
    pool = sorted(w for w in gaengig(woerter("woerter5"), min_zipf) if w not in used)
    return random.Random(seed).sample(pool, min(anzahl, len(pool)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("anzahl", type=int, nargs="?", default=30)
    parser.add_argument("--min-zipf", type=float, default=3.8, help="wie gängig (Standard 3.8, höher = bekannter)")
    parser.add_argument("--ohne", help="Textdatei mit Wörtern, die schon dran waren")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    ohne = open(args.ohne, encoding="utf-8").read().split() if args.ohne else ()
    print("\n".join(vorschlaege(args.anzahl, args.min_zipf, ohne, args.seed)))
