# Rätsel-Werkstatt

Helfer zum Bauen der Rätsel für Tills Blog (Wortraten, Buchstabenrad, Roter Faden, Vierergruppen, Sudoku, Kreuzworträtsel).
Nichts geht direkt in den Blog: Ergebnisse ansehen, auswählen, im Admin von Hand eintragen.

## Webseite

https://cyrilaeberhard.github.io/raetsel-werkstatt/ (läuft ganz im Browser, ohne Server).

- `index.html`, `werkstatt.js`: die Seite und die ganze Logik.
- `kreuz.js`: Kreuzworträtsel. Sucht ein Muster mit grossen Buchstabenflächen und genau der gewünschten Wortzahl, setzt
  Themenwörter (Kategorie oder eigene) und füllt den Rest je nach Schwierigkeit mit geläufigen oder seltenen Wörtern. Dreibuchstabige Wörter stehen als Liste in der Datei.
- `sudoku-worker.js`: rechnet bei Sudoku Ultra auf je einem Prozessorkern.
- `daten.js`: Wörter mit Häufigkeit, erzeugt von `export.py` (nicht von Hand ändern).
- Sperrliste auf der Seite gilt nur im eigenen Browser. Dauerhaft: in `sperrliste.txt` eintragen, dann
  `pip install wordfreq && python3 export.py`, committen, pushen.
- `wortschatz.tsv`: alle geprüften Wörter, siehe «Wortschatz».
- `freiliste.txt`: deutsche Wörter, die der Englisch-Filter sonst sperrt (OLIVE, VETERAN).
- Lokal ansehen: `python3 -m http.server` im Ordner, dann http://127.0.0.1:8000
- Selbsttest: `node test.mjs`

## Roter Faden automatisch

«Thema vorschlagen» wählt eine Kategorie, dazu Wörter mit zusammen 24 bis 48 Buchstaben, und legt das Feld.
Der Faden ist der Name der Kategorie in einem Wort (SCHWEIZERSEEN).
Wie bei «Strands» der NYT steht über dem Feld nur ein vager Hinweis («Stille Wasser»), der Faden löst ihn auf.
Die Hinweise stehen in `hinweise.js`, einer pro Kategorie mit Note 3; bei den übrigen bleibt das Feld leer, dann selbst einen schreiben.

## Vierergruppen automatisch

«Rätsel vorschlagen» stellt drei Rätsel aus den Kategorien mit Note 3 zusammen, gemischt wie bei der NYT:
je eine Gruppe Wissen, Synonyme, Doppelsinn («Kann man knacken») und Wortspiel («Vor …»), von leicht bis knifflig.
Note 2 heisst: nur im Reiter Kategorien, nicht in den Vorschlägen.
Der eigene Pool bleibt unberührt.

## Wortschatz

`wortschatz.tsv` ist die Grundlage aller Rätsel: deutsche Wörter mit 3 bis 8 Buchstaben (auch gebeugt), die in einem freien Wörterbuch
stehen und die eine zweite Quelle bestätigt. Etablierte Fremdwörter wie COURAGE gehören dazu, Namen, Abkürzungen und alte
Schreibweisen nicht. Die Spalte «quellen» sagt, wer das Wort kennt:

| | Quelle | Lizenz |
|---|---|---|
| W | deutsches Wiktionary | CC BY-SA 4.0 |
| E | deutsche Einträge im englischen Wiktionary | CC BY-SA 4.0 |
| A | amtliches Wörterverzeichnis 2024, Rat für deutsche Rechtschreibung | nur zum Abgleich |
| O | OpenThesaurus | CC BY-SA 4.0 oder LGPL |
| H | Rechtschreibprüfung Hunspell (CH, DE, AT) | GPL, nur zum Abgleich |
| G | `woerter.txt` (german-wordlist) | CC0 |
| X | `wortschatz-extra.txt`, von Hand | |

N heisst: auch ein Name. Der Duden ist nicht dabei, er ist nicht frei und sperrt automatische Abfragen.
Für Lösungen nimmt `export.py` davon nur geläufige Wörter, ohne `sperrliste.txt`.

- Wort fehlt: im Duden nachschlagen, in `wortschatz-extra.txt` eintragen, neu bauen.
- Wort soll nicht vorkommen: in `sperrliste.txt` eintragen, `export.py` genügt.
- `aussortiert.tsv`: was aus `woerter.txt` wegfiel (nicht im Git).

Neu bauen (eine halbe Minute, Downloads etwa 430 MB), alles in einen Ordner `quellen` ausserhalb des Projekts:

    curl -LO https://kaikki.org/dewiktionary/raw-wiktextract-data.jsonl.gz
    curl -LO https://kaikki.org/dictionary/German/kaikki.org-dictionary-German.jsonl.gz
    curl -LO https://www.openthesaurus.de/export/OpenThesaurus-Textversion.zip && unzip OpenThesaurus-Textversion.zip
    for l in CH DE AT; do for e in dic aff; do curl -LO https://raw.githubusercontent.com/LibreOffice/dictionaries/master/de/de_${l}_frami.$e; done; done

Dazu das «Amtliche Regelwerk 2024» von rechtschreibrat.com als `regelwerk.pdf`. Dann im Projekt:

    pip install chunspell pypdf wordfreq
    python3 wortschatz.py <pfad>/quellen && python3 export.py

## Kategorien

Reiter «Kategorien»: rund 3500 Gruppen (Oberbegriffe, um die Ecke gedachte, «Vor/Nach X», Herkunft, Wortspiele, Allgemeinwissen …), aus dem deutschen
Wiktionary, von einer KI geprüft und ergänzt. Neu bauen (etwa eine Minute):

    curl -LO https://kaikki.org/dewiktionary/raw-wiktextract-data.jsonl.gz
    python3 kategorien.py raw-wiktextract-data.jsonl.gz && python3 export.py

- `auslese.tsv`: das Urteil zu jeder Kategorie (Note, gute und schlechte Wörter). Hier von Hand ändern oder eigene
  Kategorien ergänzen, dann `kategorien.py` laufen lassen. Auf die Seite kommen nur Note 2 und 3.
- `ungeprueft.tsv`: neue Kategorien, die nach einem frischen Datenabzug noch kein Urteil haben (nicht im Git).
- `kategorien.js`: für die Webseite.
- `woerter-kategorien.tsv`: alle Wörter mit Grundform, Wortart und Kategorien (16 MB, nicht im Git).
- `wiktionary.py`: liest den Datenabzug.

## Python-Version (nur Mac)

`python3 app.py` startet die ältere Server-Version auf http://127.0.0.1:8765 (`oberflaeche.html`).
Alle Skripte gehen auch im Terminal, `python3 <skript>.py -h` zeigt die Optionen.

## Daten

`woerter.txt`, `woerter5.txt`: Kopien der Wortlisten aus dem Blog (github.com/enz/german-wordlist, CC0-1.0). Nur noch eine Quelle
für `wortschatz.tsv`, der Blog selbst prüft Eingaben weiter mit seiner eigenen Kopie.
Häufigkeiten aus wordfreq (github.com/rspeer/wordfreq).
`kategorien.js`: aus de.wiktionary.org über kaikki.org, bearbeitet, Lizenz CC BY-SA 4.0.
