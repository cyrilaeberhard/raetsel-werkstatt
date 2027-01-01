"""Builds schweiz.tsv: on how many Swiss websites each word of wortschatz.tsv is used today.

    python3 schweiz.py <folder>       # the folder holds ch_*.parquet, made by --holen
    python3 schweiz.py <folder> --holen data/deu_Latn/train/003_00000.parquet

Source: FineWeb-2 (HuggingFaceFW, ODC-By 1.0), German pages of .ch sites crawled since 2022.
Websites are counted, not single uses: a word that one shop repeats a thousand times is not common.
The general German frequency (wordfreq) counts as much as VORWISSEN websites more, so that a rare word does not
depend on chance. The result is on the scale of wordfreq (3 = rare, 4 = everyday): same spread, new order.
gemeinsam.zipf() reads it for all puzzles.
Needs: pip install duckdb wordfreq
"""
import argparse
import math
import re
from collections import defaultdict
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

from gemeinsam import HIER, upper, wordfreq, wortschatz

QUELLE = "https://huggingface.co/datasets/HuggingFaceFW/fineweb-2/resolve/main/"
ZEILEN = 80_000  # pages read per file, about one in twenty is Swiss; the files hold three million
VORWISSEN = 0.5  # share of the counted websites
WORT = re.compile(r"[^\W\d_]{3,}")


def holen(folder: Path, file: str) -> None:
    import duckdb

    target = folder / f"ch_{Path(file).stem}.parquet"
    con = duckdb.connect()
    con.execute("install httpfs; load httpfs; set threads=6; set memory_limit='2GB'; set http_retries=6")
    con.execute(
        f"""copy (select url, text from read_parquet('{QUELLE + file}', file_row_number=true)
        where file_row_number < {ZEILEN} and date >= '2022' and regexp_matches(url, '^https?://[^/]+\\.ch(/|:|$)'))
        to '{target}' (format parquet, compression zstd)"""
    )


def website(url: str) -> str:
    """www.sbb.ch and shop.sbb.ch are one website."""
    return ".".join((urlsplit(url).hostname or "").split(".")[-2:])


def zaehlen(seiten) -> tuple[dict[str, int], int]:
    """For every known word the number of websites that use it, and the number of all websites."""
    bekannt, sites, alle = wortschatz(), defaultdict(set), set()
    for url, text in seiten:
        site = website(url)
        alle.add(site)
        for word in {upper(w) for w in WORT.findall(text)}:
            if word in bekannt:
                sites[word].add(site)
    return {w: len(s) for w, s in sites.items()}, len(alle)


def haeufigkeit(counts: dict[str, int], total: int, allgemein: dict[str, float]) -> dict[str, float]:
    """Swiss frequency of every word in `allgemein` (its general frequency), on the same scale."""
    # Uses per website, if they are spread by chance: a word on every second site is used more than half a time per site.
    uses = {w: -math.log(1 - min(n, total - 0.5) / total) for w, n in counts.items() if w in allgemein}
    shift = median(allgemein[w] - math.log10(u) for w, u in uses.items() if allgemein[w] > 0 and counts[w] >= 20)
    score = {w: uses.get(w, 0) + VORWISSEN * (10 ** (z - shift) if z else 0) for w, z in allgemein.items()}
    order = sorted((w for w in score if score[w]), key=lambda w: (-score[w], w))
    return dict(zip(order, sorted(allgemein.values(), reverse=True)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--holen", metavar="DATEI", help="download the Swiss pages of this FineWeb-2 file")
    args = parser.parse_args()
    if args.holen:
        holen(args.folder, args.holen)
    else:
        import duckdb

        rows = duckdb.sql(f"select distinct on (text) url, text from '{args.folder}/ch_*.parquet'")
        counts, total = zaehlen(rows.fetchall())
        z = haeufigkeit(counts, total, {w: wordfreq(w) for w in wortschatz()})
        lines = [f"{w}\t{z[w]:.2f}\t{counts.get(w, 0)}\n" for w in sorted(z) if z[w] > 0]
        (HIER / "schweiz.tsv").write_text("wort\thaeufigkeit\twebsites\n" + "".join(lines), encoding="utf-8")
        print(f"schweiz.tsv: {len(lines)} Wörter aus {total} Websites")
