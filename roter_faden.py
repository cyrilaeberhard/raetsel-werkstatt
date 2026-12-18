"""Roter Faden: lays out your words in the 6-column field so that each fits only one way.
The theme and the words are yours, the script only finds the layout.

    python3 roter_faden.py WINTERSACHEN STIEFEL MÜTZE MANTEL SOCKEN

The first word is the thread (runs edge to edge). All letters together: 24, 30, 36, 42 or 48.
In the admin form: pick the number of rows, type the words in the same order, then click each word's
letters in the order shown (row and column, both from 1). Run again for a different layout.
"""
import argparse
import random
import sys
import time
from itertools import islice

from gemeinsam import gaengig, upper, woerter

COLS = 6


def touches(a: int, b: int) -> bool:
    return a != b and abs(a % COLS - b % COLS) <= 1 and abs(a // COLS - b // COLS) <= 1


def neighbours(size: int) -> list[list[int]]:
    return [[b for b in range(size) if touches(a, b)] for a in range(size)]


def paths(start: int, length: int, free: set[int], nb, rng):
    """Random simple paths of `length` cells from `start` through free cells."""
    path = [start]

    def walk():
        if len(path) == length:
            yield path[:]
            return
        nxt = [n for n in nb[path[-1]] if n in free and n not in path]
        rng.shuffle(nxt)
        for n in nxt:
            path.append(n)
            yield from walk()
            path.pop()

    yield from walk()


def fillable(free: set[int], lengths: list[int], nb) -> bool:
    """Every patch of free cells must be a sum of some remaining word lengths."""
    sums = {0}
    for n in lengths:
        sums |= {s + n for s in sums}
    left = set(free)
    while left:
        stack, size = [left.pop()], 0
        while stack:
            cell = stack.pop()
            size += 1
            for n in nb[cell]:
                if n in left:
                    left.remove(n)
                    stack.append(n)
        if size not in sums:
            return False
    return True


def fill(free: set[int], words: list[str], nb, rng, deadline: float, letters: list[str], placed: list[str]) -> dict[str, list[int]] | None:
    """Cover all free cells with the words. The lowest free cell is an end of some word.
    A word that fits twice now still fits twice once more letters are in, so that prunes early."""
    if not words:
        return {}
    if time.monotonic() > deadline:
        return None
    start = min(free)
    for word in sorted(set(words), key=lambda w: rng.random()):
        rest = list(words)
        rest.remove(word)
        for path in islice(paths(start, len(word), free, nb, rng), 12):
            left = free - set(path)
            if not fillable(left, [len(w) for w in rest], nb):
                continue
            for cells in rng.sample([path, path[::-1]], 2):
                for cell, letter in zip(cells, word):
                    letters[cell] = letter
                if all(count_placements(letters, w, nb) == 1 for w in [*placed, word]):
                    done = fill(left, rest, nb, rng, deadline, letters, [*placed, word])
                    if done is not None:
                        return {word: cells, **done}
                for cell in cells:
                    letters[cell] = ""
    return None


def count_placements(letters: list[str], word: str, nb) -> int:
    """Like countPlacements in roter-faden.ts: different cell sets that spell the word, up to 2."""
    found = set()

    def walk(path):
        if len(found) > 1:
            return
        if len(path) == len(word):
            found.add(frozenset(path))
            return
        cells = nb[path[-1]] if path else range(len(letters))
        for cell in cells:
            if letters[cell] == word[len(path)] and cell not in path:
                walk(path + [cell])

    walk([])
    return len(found)


def auch_drin(letters: list[str], nb, words: list[str]) -> list[str]:
    """Common words that can be laid too, so you can spot ones that fit the theme."""
    pairs = {letters[a] + letters[b] for a in range(len(letters)) for b in nb[a]}
    found = [
        w for w in woerter("woerter")
        if not any(w in own for own in words) and all(w[i : i + 2] in pairs for i in range(len(w) - 1))
        and count_placements(letters, w, nb)
    ]
    return gaengig(found, 3.0)


def board(thread: str, others: list[str], rng, seconds: float, verboten: tuple[str, ...] = ()) -> dict | None:
    """`verboten`: words that must not be layable. Parts of your own words are ignored, they always are."""
    verboten = [v for v in verboten if not any(v in w for w in [thread, *others])]
    size = len(thread) + sum(map(len, others))
    rows = size // COLS
    nb = neighbours(size)
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        # The thread first, from the left edge to the right or from the top to the bottom.
        across = rng.random() < 0.5
        start = rng.randrange(rows) * COLS if across else rng.randrange(COLS)
        for path in islice(paths(start, len(thread), set(range(size)), nb, rng), 50):
            spans = {c % COLS for c in path} >= {0, COLS - 1} if across else {c // COLS for c in path} >= {0, rows - 1}
            if not spans or not fillable(set(range(size)) - set(path), [len(w) for w in others], nb):
                continue
            letters = [""] * size
            for cell, letter in zip(path, thread):
                letters[cell] = letter
            if count_placements(letters, thread, nb) > 1:
                continue
            placed = fill(set(range(size)) - set(path), others, nb, rng, min(deadline, time.monotonic() + 3), letters, [thread])
            if placed is not None and not any(count_placements(letters, v, nb) for v in verboten):
                words = [{"word": thread, "cells": path}] + [{"word": w, "cells": placed[w]} for w in others]
                return {"words": words, "auch": auch_drin(letters, nb, [thread, *others])}
    return None


def problem(thread: str, others: list[str]) -> str | None:
    words = [thread, *others]
    size = sum(map(len, words))
    if size % COLS or not 4 <= size // COLS <= 8:
        return f"{size} Buchstaben, es braucht 24, 30, 36, 42 oder 48"
    if len(words) > 16 or len(set(words)) != len(words):
        return "höchstens 16 Wörter, keines doppelt"
    if any(len(w) < 3 or not w.isalpha() for w in words):
        return "nur Buchstaben, Wörter ab drei Buchstaben"
    return None


def zeigen(words: list[dict]) -> str:
    size = sum(len(w["cells"]) for w in words)
    letters = [""] * size
    for w in words:
        for cell, letter in zip(w["cells"], w["word"]):
            letters[cell] = letter
    grid = "\n".join("   " + "  ".join(letters[i : i + COLS]) for i in range(0, size, COLS))
    weg = "\n".join(f'{w["word"]:<14}' + "  ".join(f"{c // COLS + 1}/{c % COLS + 1}" for c in w["cells"]) for w in words)
    return f"Reihen: {size // COLS}\n\n{grid}\n\nWeg (Reihe/Spalte):\n{weg}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("woerter", nargs="+", help="erst der rote Faden, dann die Themenwörter")
    parser.add_argument("--nicht", nargs="*", default=[], help="Wörter, die sich nicht legen lassen dürfen")
    parser.add_argument("--sekunden", type=float, default=30, help="Suchzeit (Standard 30)")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    thread, *others = (upper(w) for w in args.woerter)
    if why := problem(thread, others):
        sys.exit(why)
    result = board(thread, others, random.Random(args.seed), args.sekunden, tuple(map(upper, args.nicht)))
    if result is None:
        sys.exit("Kein Feld gefunden, in dem jedes Wort nur einmal passt. Andere Wörter oder mehr --sekunden.")
    print(zeigen(result["words"]))
    print("\nAuch im Feld:", " ".join(result["auch"]) or "nichts")
