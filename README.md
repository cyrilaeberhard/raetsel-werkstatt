# Rätsel-Werkstatt

Helfer zum Bauen der Rätsel für Tills Blog (Wortraten, Buchstabenrad, Roter Faden, Vierergruppen, Sudoku).
Nichts geht direkt in den Blog: Ergebnisse ansehen, auswählen, im Admin von Hand eintragen.

## Webseite

https://cyrilaeberhard.github.io/raetsel-werkstatt/ (läuft ganz im Browser, ohne Server).

- `index.html`, `werkstatt.js`: die Seite und die ganze Logik.
- `sudoku-worker.js`: rechnet bei Sudoku Ultra auf je einem Prozessorkern.
- `daten.js`: Wörter mit Häufigkeit, erzeugt von `export.py` (nicht von Hand ändern).
- Sperrliste auf der Seite gilt nur im eigenen Browser. Dauerhaft: in `sperrliste.txt` eintragen, dann
  `pip install wordfreq && python3 export.py`, committen, pushen.
- Lokal ansehen: `python3 -m http.server` im Ordner, dann http://127.0.0.1:8000
- Selbsttest: `node test.mjs`

## Python-Version (nur Mac)

`python3 app.py` startet die ältere Server-Version auf http://127.0.0.1:8765 (`oberflaeche.html`).
Alle Skripte gehen auch im Terminal, `python3 <skript>.py -h` zeigt die Optionen.

## Daten

`woerter.txt`, `woerter5.txt`: Kopien der Wortlisten aus dem Blog (github.com/enz/german-wordlist, CC0-1.0).
Häufigkeiten aus wordfreq (github.com/rspeer/wordfreq).
