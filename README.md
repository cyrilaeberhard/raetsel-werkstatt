# Rätsel-Werkstatt

Helfer zum Bauen der Rätsel für Tills Blog (Wortraten, Buchstabenrad, Roter Faden, Vierergruppen, Sudoku).
Die Skripte schreiben nichts in den Blog: Ergebnisse ansehen, auswählen, im Admin von Hand eintragen.

    pip install wordfreq
    python3 app.py            # Weboberfläche auf http://127.0.0.1:8765

Alles geht auch im Terminal, `python3 <skript>.py -h` zeigt die Optionen:
`wort.py`, `buchstabenrad.py`, `roter_faden.py`, `vierergruppen.py`, `sudoku.py`.

- `sperrliste.txt`: Wörter, die nie vorgeschlagen werden (`WORT*` sperrt alles, was so anfängt).
- `woerter.txt`, `woerter5.txt`: Kopien der Wortlisten aus dem Blog (`src/lib/spiele/woerter*.ts`,
  github.com/enz/german-wordlist, CC0-1.0). Ändern sich die Listen im Blog, hier neu kopieren.
- `python3 test_raetsel.py`: Selbsttest.
