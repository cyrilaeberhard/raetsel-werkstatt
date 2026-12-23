"""Self-check for the generators: python3 test_raetsel.py"""
import random

import roter_faden as rf
import sudoku
from gemeinsam import gesperrt

rng = random.Random(1)

givens = sudoku.sudoku(rng, 28)
grid = [int(g or 0) for g in givens]
assert sudoku.solve(grid[:], 2) == 1, "Sudoku braucht genau eine Lösung"

board = rf.board("WINTERSACHEN", "STIEFEL MÜTZE MANTEL SOCKEN".split(), rng, 30)
assert board, "kein Feld gefunden"
cells = [c for w in board["words"] for c in w["cells"]]
assert sorted(cells) == list(range(36)), "jedes Feld genau einmal"
nb = rf.neighbours(36)
letters = [""] * 36
for w in board["words"]:
    assert all(rf.touches(a, b) for a, b in zip(w["cells"], w["cells"][1:])), w["word"]
    for c, l in zip(w["cells"], w["word"]):
        letters[c] = l
assert all(rf.count_placements(letters, w["word"], nb) == 1 for w in board["words"]), "ein Wort passt zweimal"
ohne = rf.board("MARKER", "PROBE KREIDE BUCH STIFT LEHRER HEFT".split(), rng, 30, ("ETUI", "LEHRE", "RUTE"))
assert ohne, "kein Feld ohne verbotene Wörter"
feld = [""] * 36
for w in ohne["words"]:
    for c, l in zip(w["cells"], w["word"]):
        feld[c] = l
assert not rf.count_placements(feld, "ETUI", nb) and not rf.count_placements(feld, "RUTE", nb)
assert rf.problem("ZU", ["KURZ"]) is not None
assert gesperrt("NEGER") and gesperrt("HUREN") and gesperrt("GIRL") and not gesperrt("STERN")
assert not gesperrt("OLIVE") and gesperrt("HOUSE")
print("ok")
