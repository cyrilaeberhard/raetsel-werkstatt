"""Self-check for the generators: python3 test_raetsel.py"""
import random

import roter_faden as rf
import sudoku
import wortschatz as ws
from gemeinsam import eher_name, gesperrt, wortschatz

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

# The list itself: real words, loanwords from French, inflected forms; no invented words, names, abbreviations, wrong forms
for w in "COURAGE TROTTOIR COIFFEUR VELO BILLETT NIVEAU MILIEU STAUNEST RÜGENDEN STRASSE WARZEN ZURECHT LÖSCHUNG GRÖSSTEN NIMM HILF HOF AAS KONVENT ATLAS LOTUS".split():
    assert w in wortschatz(), f"{w} fehlt"
for w in "UMZÖG ÄDRIGST KNORZERN FEET WRIGHT FIREFOX BERLIN CHINA ROBERT FIFA HEGELS HÄTT FÄND NEHM HELF VERGESS ULM".split():
    assert w not in wortschatz(), f"{w} gehört nicht hinein"
assert "HANS" in eher_name() and "HOF" not in eher_name()
assert not ws.zaehlt("X", "G", set()) and not ws.zaehlt("X", "GH", set()) and not ws.zaehlt("X", "OG", set())
assert ws.zaehlt("X", "WG", set()) and ws.zaehlt("X", "WE", set()) and not ws.zaehlt("WARE", "WEG", {"tabu"})
assert ws.adjektivform("RÜGENDEN", {"RÜGEND"}) == "RÜGEND" and not ws.adjektivform("UMZÖG", {"UMZ"})
print("ok")
