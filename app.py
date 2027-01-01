"""Local web page for the puzzle helpers. Only on this computer (127.0.0.1), writes nothing
except sperrliste.txt when you block a word.

    python3 app.py          # opens http://127.0.0.1:8765
"""
import json
import sys
import random
import re
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import buchstabenrad
import gemeinsam
import roter_faden
import sudoku
import vierergruppen
import wort

PORT = 8765
SEITE = gemeinsam.HIER / "oberflaeche.html"


def zahl(value, default: float, low: float, high: float) -> float:
    try:
        return min(high, max(low, float(value)))
    except (TypeError, ValueError):
        return default


def wort_api(body: dict):
    return {"words": wort.vorschlaege(int(zahl(body.get("anzahl"), 30, 1, 300)), zahl(body.get("min_zipf"), 3.8, 0, 7), str(body.get("ohne", "")).split())}


def rad_api(body: dict):
    min_zipf = zahl(body.get("min_zipf"), buchstabenrad.LOESUNG, 0, 7)
    if body.get("mitte") or body.get("aussen"):
        return {"wheels": [buchstabenrad.rad(str(body.get("mitte", "")), str(body.get("aussen", "")), min_zipf)]}
    if body.get("wort"):
        return {"centers": buchstabenrad.mitten(str(body["wort"]), min_zipf)}
    return {"wheels": buchstabenrad.vorschlaege(int(zahl(body.get("anzahl"), 3, 1, 10)), min_zipf)}


def faden_api(body: dict):
    words = [gemeinsam.upper(w) for w in str(body.get("woerter", "")).split()]
    if not words:
        raise ValueError("Bitte Wörter eingeben, zuerst den roten Faden.")
    thread, *others = words
    if why := roter_faden.problem(thread, others):
        raise ValueError(why)
    result = roter_faden.board(thread, others, random.Random(), zahl(body.get("sekunden"), 20, 1, 120), tuple(gemeinsam.upper(w) for w in str(body.get("nicht", "")).split()))
    if result is None:
        raise ValueError("Kein Feld gefunden, in dem jedes Wort nur einmal passt. Andere Wörter oder länger suchen.")
    return {"cols": roter_faden.COLS, **result}


def sudoku_api(body: dict):
    return {"givens": sudoku.sudoku(random.Random(), int(zahl(body.get("vorgaben"), 28, 17, 60)))}


def gruppen_api(body: dict):
    puzzles, rest = vierergruppen.zusammenstellen(str(body.get("text", "")))
    return {"puzzles": puzzles, "rest": rest}


def sperren_api(body: dict):
    word = gemeinsam.upper(str(body.get("wort", "")))
    if not re.fullmatch(r"[A-ZÄÖÜ]{2,}\*?", word):
        raise ValueError("Nur Buchstaben, am Schluss darf ein * stehen.")
    with open(gemeinsam.HIER / "sperrliste.txt", "a", encoding="utf-8") as f:
        f.write(word + "\n")
    gemeinsam._sperrliste.cache_clear()
    return {"ok": word}


ROUTES = {"/api/wort": wort_api, "/api/rad": rad_api, "/api/faden": faden_api, "/api/sudoku": sudoku_api, "/api/gruppen": gruppen_api, "/api/sperren": sperren_api}


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/":
            return self.send(404, b"", "text/plain")
        self.send(200, SEITE.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self):
        route = ROUTES.get(self.path)
        if not route:
            return self.send(404, b"", "text/plain")
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 100_000)
            body = json.loads(self.rfile.read(length) or b"{}")
            status, result = 200, route(body if isinstance(body, dict) else {})
        except ValueError as error:  # also bad JSON
            status, result = 400, {"error": str(error)}
        self.send(status, json.dumps(result, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Rätsel-Werkstatt: http://127.0.0.1:{PORT}  (Ctrl+C beendet)")
    if "--kein-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
