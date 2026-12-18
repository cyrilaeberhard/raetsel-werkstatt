"""Sudoku with exactly one solution. Fewer givens = harder. Type the digits into the admin grid,
dots stay empty; the admin form checks again on save.

    python3 sudoku.py            # one Sudoku, 28 givens
    python3 sudoku.py 3 --vorgaben 24
"""
import argparse
import random

PEERS = [
    {j for j in range(81) if j != i and (j // 9 == i // 9 or j % 9 == i % 9 or (j // 27, j % 9 // 3) == (i // 27, i % 9 // 3))}
    for i in range(81)
]


def solve(grid: list[int], limit: int, rng=None) -> int:
    """Count solutions up to `limit`; fills `grid` with the first one found. rng shuffles the digits."""
    best, options = -1, []
    for i in range(81):
        if grid[i]:
            continue
        free = [d for d in range(1, 10) if d not in {grid[j] for j in PEERS[i]}]
        if best < 0 or len(free) < len(options):
            best, options = i, free
    if best < 0:
        return 1
    if rng:
        rng.shuffle(options)
    total = 0
    for d in options:
        grid[best] = d
        total += solve(grid, limit - total, rng)
        if total >= limit:
            return total
    grid[best] = 0
    return total


def sudoku(rng, target: int) -> list[str]:
    full = [0] * 81
    solve(full, 1, rng)
    givens = full[:]
    for i in rng.sample(range(81), 81):
        if sum(map(bool, givens)) <= target:
            break
        trial = givens[:]
        trial[i] = 0
        if solve(trial[:], 2) == 1:
            givens = trial
    return [str(d) if d else "" for d in givens]


def zeigen(givens: list[str]) -> str:
    rows = []
    for r in range(9):
        cells = [givens[r * 9 + c] or "." for c in range(9)]
        rows.append(" | ".join(" ".join(cells[i : i + 3]) for i in (0, 3, 6)))
        if r in (2, 5):
            rows.append("------+-------+------")
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("anzahl", type=int, nargs="?", default=1)
    parser.add_argument("--vorgaben", type=int, default=28, help="Zielzahl Vorgaben (Standard 28; unter ~24 klappt selten)")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    for _ in range(args.anzahl):
        givens = sudoku(rng, args.vorgaben)
        print(f"{sum(map(bool, givens))} Vorgaben\n{zeigen(givens)}\n")
