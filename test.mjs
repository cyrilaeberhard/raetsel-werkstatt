// Self-check: node test.mjs
import assert from "node:assert/strict"
import * as w from "./werkstatt.js"
import { HINWEISE } from "./hinweise.js"
import { readFileSync } from "node:fs"
import { DREI, STUFEN, ZWEI, kreuzwort, themaWoerter } from "./kreuz.js"

const wortschatz = new Set(readFileSync(new URL("wortschatz.tsv", import.meta.url), "utf8").split("\n").slice(1).map((l) => l.split("\t")[0]))
assert.deepEqual([...DREI, ...w.LANGE.map((e) => e.w), ...w.wortVorschlaege(9999)].filter((x) => !wortschatz.has(x)), [], "nur geprüfte Wörter")

const givens = w.sudoku(28)
assert.equal(w.solve(givens.map(Number), 2), 1, "Sudoku braucht genau eine Lösung")

const board = w.roterFaden("WINTERSACHEN", ["STIEFEL", "MÜTZE", "MANTEL", "SOCKEN"], 30)
assert.ok(board, "kein Feld gefunden")
const cells = board.words.flatMap((x) => x.cells)
assert.deepEqual([...cells].sort((a, b) => a - b), [...Array(36).keys()], "jedes Feld genau einmal")
const letters = Array(36).fill("")
for (const { word, cells: path } of board.words) {
  path.forEach((c, i) => (letters[c] = word[i]))
  assert.ok(path.every((c, i) => i === 0 || w.touches(path[i - 1], c)), word)
}
const cols = board.words[0].cells.map((c) => c % 6), rows = board.words[0].cells.map((c) => Math.floor(c / 6))
assert.ok((cols.includes(0) && cols.includes(5)) || (rows.includes(0) && rows.includes(5)), "Faden von Rand zu Rand")
for (const { word } of board.words) assert.equal(w.countPlacements(letters, word), 1, `${word} passt zweimal`)
assert.ok(w.problem("ZU", ["KURZ"]))

const ohne = w.roterFaden("MARKER", ["PROBE", "KREIDE", "BUCH", "STIFT", "LEHRER", "HEFT"], 30, ["ETUI", "RUTE", "LEHRE"])
assert.ok(ohne, "kein Feld ohne verbotene Wörter")
const feld = Array(36).fill("")
for (const { word, cells: path } of ohne.words) path.forEach((c, i) => (feld[c] = word[i]))
assert.ok(!w.countPlacements(feld, "ETUI") && !w.countPlacements(feld, "RUTE"))
assert.ok(ohne.auch.length && ohne.auch.every((x) => w.countPlacements(feld, x)) && !ohne.auch.includes("ETUI"))

assert.ok(w.punkte(ohne.auch) >= ohne.auch.length, "jedes Zusatzwort kostet mindestens einen Punkt")
assert.equal(w.punkte([]), 0)

const r = w.rad("C", "FISHER")
assert.ok(r.words.includes("FISCH") && r.full.includes("FISCHER") && !r.words.includes("ESCH"))
assert.throws(() => w.rad("C", "FISH"))
const volley = w.rad("L", "VOEYBA")
for (const x of ["VOLLEYBALL", "VOLLEY", "VELO", "OVAL"]) assert.ok(volley.words.includes(x), `${x} ist eine Lösung`)
for (const x of ["BELL", "BABBEL", "BOLA"]) assert.ok(volley.maybe.includes(x), `${x} ist ein Bonuswort`)
for (const x of ["ALVEOLE", "BELLE", "BOLLE", "VALABEL"]) assert.ok(volley.maybe.includes(x), `${x} gilt, ist aber keine Lösung`)
assert.equal(w.LANGE.find((e) => e.w === "REINGINGST").z, 0, "auch nie geschriebene Formen zählen als Bonuswort")
assert.equal(w.mitten("VULKANE").length, 7)
assert.ok(w.radVorschlaege(1)[0].words.length >= 15)

const vorschlaege = w.wortVorschlaege(30)
assert.equal(vorschlaege.length, 30)
assert.ok(vorschlaege.every((x) => x.length === 5))
assert.equal(new Set(vorschlaege).size, 30)
const einfache = new Set(w.wortVorschlaege(9999, "einfach")), schwere = new Set(w.wortVorschlaege(9999, "schwer"))
assert.equal(vorschlaege.filter((x) => einfache.has(x)).length, 10)
assert.equal(vorschlaege.filter((x) => schwere.has(x)).length, 10)
assert.equal(w.wortVorschlaege(7).length, 7)
assert.equal(w.wortVorschlaege(300).length, 300)
const stufen = ["einfach", "mittel", "schwer"].map((s) => w.wortVorschlaege(9999, s))
assert.equal(new Set(stufen.flat()).size, stufen.flat().length, "jedes Wort in genau einer Stufe")
assert.ok(stufen.every((s) => s.length > 300) && !stufen.flat().includes("WIRST"))
for (const stufe of ["einfach", "mittel", "schwer"]) {
  const s = w.sudokuStufe(stufe)
  assert.equal(w.sudokuMessen(s), stufe)
  assert.equal(w.solve(s.map(Number), 2), 1)
  assert.equal(w.wortVorschlaege(5, stufe).length, 5)
  assert.equal(w.radStufe(w.radVorschlaege(1, w.LOESUNG, stufe)[0].words), stufe)
}
const ultra = await w.sudokuUltra(500)
assert.ok(ultra.count > 1 && ultra.raten + ultra.score > 0)
const bild = "..4...8...85...49..2.9....6.1........58.9..7.3...71......56..48.......3...2...5..".split("").map((c) => (c === "." ? "" : c))
assert.deepEqual(w.sudokuTechniken(bild), { locked: 3, subset: 1, fish: 0, solved: true, score: 6 })
assert.equal(w.sudokuMessen(bild), "schwer")
assert.equal(w.sudokuRaten(bild), 0)
assert.ok(w.haerter({ raten: 2, score: 0 }, { raten: 1, score: 9 }) && !w.haerter({ raten: 1, score: 1 }, { raten: 1, score: 2 }))
assert.ok(w.sudokuTechniken(w.sudokuStufe("schwer")).score >= 6)
assert.equal(w.solve(ultra.givens.map(Number), 2), 1)
w.setBlocked(["STERN", "HAUS*"])
assert.ok(w.gesperrt("STERN") && w.gesperrt("HAUSE") && !w.gesperrt("MAUS"))
w.setBlocked([])

const pool = "A: Turm, Läufer, Springer, Dame\nB: Hand, Turn, Schnee, Roll\nC: Rot, Blau, Grün, Gelb\nD: Jass, Poker, Skat, Bridge\nE: Eins, Zwei, Drei, Vier"
const { puzzles, rest } = w.zusammenstellen(pool)
assert.equal(puzzles.length, 1)
assert.equal(rest.length, 1)
assert.throws(() => w.lesen("X: a, b"))
const doppelt = "A: Bank, Stuhl, Tisch, Sofa, Bett\nB: Bank, Haus, Uhr, Deck, Platz\nC: Rot, Blau, Grün, Gelb\nD: Jass, Poker, Skat, Bridge"
for (let i = 0; i < 20; i++) assert.ok(!w.zusammenstellen(doppelt).puzzles[0].some((g) => g.words.includes("BANK")), "BANK passt zweimal")
assert.ok(!w.zusammenstellen(doppelt, [{ name: "A", words: ["JASS"] }]).puzzles.length, "JASS passt auch zu A")

const { KATEGORIEN } = await import("./kategorien.js")
const liste = w.kategorienLesen(KATEGORIEN)
assert.ok(liste.find((k) => k.name === "Berühmte Maler").words.includes("MONET"), "Namen in Wissensgruppen")
assert.ok(!liste.some((k) => k.words.includes("BLOWJOB") || (k.art !== "Allgemeinwissen" && k.words.includes("MOSER"))))
assert.ok(liste.length > 2000 && liste.every((k) => k.art && [2, 3].includes(k.note) && k.name.length <= 80 && k.words.length >= 4))
assert.ok(!liste.some((k) => k.words.includes("HOLOCAUST")) && !liste.find((k) => k.name === "Vogel").words.includes("WASSERHAHN"))
assert.equal(w.kategorienSuchen(liste, "Vogel", "Oberbegriff")[0].name, "Vogel")
assert.ok(!w.kategorienSuchen(liste, "Vogel", "Oberbegriff")[0].words.slice(0, 12).includes("KETTE"), "Hauptbedeutung zuerst")
assert.ok(w.kategorienSuchen(liste, "Amsel").some((k) => k.name === "Vogel"))
assert.ok(w.kategorienSuchen(liste, "", "Vor …").find((k) => k.name === "Vor «kohl»").words.includes("BLUMEN"))
assert.equal(w.lesen(liste.map((k) => `${k.name}: ${k.words.slice(0, 12).join(", ")}`).join("\n")).length, liste.length, "jede Kategorie passt in den Pool")
assert.ok(w.rad("S", "TAUNEH").maybe.includes("STAUNEST"), "gebeugte Formen als Bonuswort")

const themen = liste.filter((k) => k.note === 3 && w.fadenWort(k))
for (const k of themen) {
  const woerter = w.upper(HINWEISE[k.name] ?? "").split(/[^A-ZÄÖÜ]+/).filter(Boolean)
  assert.ok(woerter.length, `Hinweis fehlt: ${k.name}`)
  const verraten = [...k.words, ...w.upper(k.name).split(" ").filter((x) => x.length >= 4 && !["KANN", "EINEN"].includes(x))]
  assert.deepEqual(woerter.filter((x) => verraten.includes(x)), [], `Hinweis verrät zu viel: ${k.name}`)
}
const seen = liste.find((k) => k.name === "Schweizer Seen")
assert.equal(w.fadenWort(seen), "SCHWEIZERSEEN")
assert.equal(w.fadenWort(liste.find((k) => k.name === "Vor «kohl»")), "")
assert.equal(w.fadenAuswahl("VOGEL", ["AMSEL", "FINK"]), null)
const auto = w.fadenAusKategorie(liste.find((k) => k.name === "Vogel" && k.art === "Oberbegriff"), 30)
const [faden, ...themenwoerter] = auto.words.map((x) => x.word)
assert.ok(faden === "VOGEL" && !w.problem(faden, themenwoerter) && themenwoerter.length >= 3)
const autoFeld = Array(auto.words.flatMap((x) => x.cells).length).fill("")
for (const { word, cells: path } of auto.words) path.forEach((c, i) => (autoFeld[c] = word[i]))
assert.ok(autoFeld.every(Boolean) && auto.words.every((x) => w.countPlacements(autoFeld, x.word) === 1))
assert.ok(auto.nicht.every((x) => !w.countPlacements(autoFeld, x)), "übrige Themenwörter dürfen nicht im Feld liegen")

const vogel = themaWoerter(liste, "Vogel")
assert.ok(vogel.words.includes("AMSEL"))
assert.deepEqual(themaWoerter([], "Kerze, Tanne, x1").words, ["KERZE", "TANNE"])
assert.deepEqual(themaWoerter([], "Au, Fe, Gold").words, ["AU", "FE", "GOLD"])
assert.throws(() => themaWoerter(liste, "Qwxyz"))
assert.ok(ZWEI.every((x) => x.length === 2 && w.isWord(x)) && ["HE", "AU", "OG", "JA"].every((x) => ZWEI.includes(x)))
/** How often three black cells lie corner to corner in a row. */
const treppen = (grid) => grid.flatMap((row, r) => row.flatMap((_, c) => [1, -1].filter((d) => [0, 1, 2].every((i) => grid[r + i]?.[c + d * i] === null)))).length
const eintrag = new Map(w.LANGE.map((e) => [e.w, e]))
for (const [anzahl, thema, stufe] of [[10, [], "mittel"], [45, [], "leicht"], [60, [], "schwer"], [100, [], "mittel"], [150, [], "mittel"], [30, vogel.words, "leicht"], [30, vogel.words, "schwer"]]) {
  const k = kreuzwort(anzahl, thema, { stufe, suche: 2 })
  for (const e of [...k.across, ...k.down].filter((x) => !x.thema)) {
    if (e.word.length === 2) assert.ok(ZWEI.includes(e.word), e.word)
    if (e.word.length <= 3) continue
    assert.ok(STUFEN[stufe](eintrag.get(e.word)), `${e.word} passt nicht zu ${stufe}`)
  }
  const alle = [...k.across, ...k.down].map((e) => e.word)
  assert.equal(alle.length, anzahl, "genau so viele Wörter wie gewünscht")
  assert.equal(new Set(alle).size, anzahl, "kein Wort doppelt")
  const zeilen = [...k.grid, ...k.grid[0].map((_, c) => k.grid.map((r) => r[c]))]
  const laeufe = zeilen.flatMap((r) => r.map((x) => x ?? " ").join("").split(/ +/)).filter((x) => x.length > 1)
  assert.deepEqual(laeufe.sort(), [...alle].sort(), "jede Buchstabenfolge ist ein Wort der Liste")
  assert.ok(k.grid.flat().filter(Boolean).length >= 0.6 * k.rows * k.cols, "grosse Flächen")
  assert.ok(alle.filter((x) => x.length === 2).length <= anzahl * 0.05, "nur wenige Wörter mit zwei Buchstaben")
  assert.ok(alle.filter((x) => x.length === 3).length <= anzahl * 0.3, "nicht zu viele Wörter mit drei Buchstaben")
  if (!thema.length) assert.ok(treppen(k.grid) <= 6, "keine langen schwarzen Diagonalen")
  assert.equal(k.across.concat(k.down).some((e) => e.thema), thema.length > 0)
}

w.setBlocked(["NASE"])
for (let i = 0; i < 50; i++) {
  const { puzzles: vorschlag } = w.gruppenVorschlaege(liste)
  assert.equal(vorschlag.length, 3)
  assert.equal(new Set(vorschlag.flat().map((g) => g.name)).size, 12, "keine Gruppe doppelt")
  for (const groups of vorschlag) {
    const quellen = groups.map((g) => liste.find((k) => k.note === 3 && k.name === g.name && g.words.every((x) => k.words.includes(x))))
    assert.ok(groups.every((g) => g.words.length === 4 && !g.words.includes("NASE")))
    assert.ok(groups.every((g, a) => quellen.every((k, b) => a === b || !g.words.some((x) => k.words.includes(x)))), "Wort passt in zweite Gruppe")
    assert.deepEqual(groups.map((g) => g.sorte), ["Wissen", "Synonyme", "Doppelsinn", "Wortspiel"], "je eine Gruppe, leicht bis knifflig")
  }
}
w.setBlocked([])
console.log("ok")
