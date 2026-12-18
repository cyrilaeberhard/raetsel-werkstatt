"""Vierergruppen: puts together puzzles from your own pool of groups. Each group is used once,
no word twice in one puzzle. Type the result into the admin form.

Pool file, one group per line, at least four words (more = more variety), # for comments:
    Schachfiguren: Turm, Läufer, Springer, Dame, König
    Vor «schuh»: Hand, Turn, Schnee, Roll, Haus

    python3 vierergruppen.py gruppen.txt        # as many puzzles as the pool gives

Tip: groups that share a candidate word (TURM in «Schachfiguren» and in «Vor -schuh») make it tricky.
"""
import argparse
import random
import sys

from gemeinsam import upper


def lesen(text: str) -> list[tuple[str, list[str]]]:
    pool = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, _, words = line.partition(":")
        words = list(dict.fromkeys(upper(w) for w in words.split(",") if w.strip()))
        if len(words) < 4 or not 1 <= len(name.strip()) <= 80:
            raise ValueError(f"Zeile braucht «Name: vier oder mehr Wörter»: {line}")
        pool.append((name.strip(), words))
    return pool


def zusammenstellen(text: str, seed: int | None = None) -> tuple[list[list[dict]], list[str]]:
    """Puzzles of four groups each, and the names of the groups left over."""
    rng = random.Random(seed)
    pool = lesen(text)
    rng.shuffle(pool)
    puzzles = []
    while len(pool) >= 4:
        groups = []
        for name, words in list(pool):
            free = [w for w in words if w not in {x for g in groups for x in g["words"]}]
            if len(free) >= 4:
                groups.append({"name": name, "words": rng.sample(free, 4)})
                pool.remove((name, words))
            if len(groups) == 4:
                break
        if len(groups) < 4:
            break
        puzzles.append(groups)
    return puzzles, [name for name, _ in pool]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pool", help="Textdatei mit Gruppen, siehe oben")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    try:
        puzzles, rest = zusammenstellen(open(args.pool, encoding="utf-8").read(), args.seed)
    except ValueError as error:
        sys.exit(error)
    for number, groups in enumerate(puzzles, 1):
        print(f"=== Rätsel {number} ===")
        for g in groups:
            print(f"{g['name']}\n   {', '.join(g['words'])}")
        print()
    if rest:
        print(f"Übrig, zu wenig für ein Rätsel: {', '.join(rest)}", file=sys.stderr)
