// All puzzle logic, used by index.html and test.mjs. Word data comes from daten.js (export.py).
import { FUENF, LANG } from "./daten.js"
import { HINWEISE } from "./hinweise.js"

export const COLS = 6
export const upper = (text) => text.trim().toLocaleUpperCase("de-CH").replace(/ß|ẞ/g, "SS")

const ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ"
const bit = (c) => 1 << ABC.indexOf(c)
const maskOf = (word) => [...word].reduce((mask, c) => mask | bit(c), 0)
const isWord = (word) => [...word].every((c) => ABC.includes(c))
const parse = (text) => text.split(" ").map((entry) => {
  const [w, z] = entry.split(":")
  return { w, z: Number(z) / 10, m: maskOf(w) }
})
const LANGE = parse(LANG)
const FUENFER = parse(FUENF)
const ZIPF = new Map(LANGE.map((e) => [e.w, e.z]))
const byGerman = (a, b) => a.localeCompare(b, "de")

export function shuffle(list) {
  const copy = [...list]
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[copy[i], copy[j]] = [copy[j], copy[i]]
  }
  return copy
}
const pick = (list) => list[Math.floor(Math.random() * list.length)]

// Words blocked in this browser, on top of sperrliste.txt (already left out of daten.js).
let extraBlocked = []
export const setBlocked = (list) => { extraBlocked = list.map(upper).filter(Boolean) }
export const gesperrt = (word) => extraBlocked.some((b) => (b.endsWith("*") ? word.startsWith(b.slice(0, -1)) : word === b))

// ---------- Wortraten ----------

/** Rarer is harder. Easy words have no letter twice; hard ones have one, or a rare letter. */
const WORT_STUFEN = {
  einfach: (e) => e.z >= 4.5 && new Set(e.w).size === 5,
  mittel: (e) => e.z >= 3.8 && e.z < 4.5,
  schwer: (e) => e.z >= 3.0 && e.z < 3.5 && (new Set(e.w).size < 5 || /[ÄÖÜJQXYVZ]/.test(e.w)),
}

/** Without a level: a third of each level, in random order (one word per day). */
export function wortVorschlaege(anzahl = 30, stufe = "", ohne = []) {
  if (!stufe) {
    const jeStufe = Object.keys(WORT_STUFEN).map((s) => wortVorschlaege(Math.ceil(anzahl / 3), s, ohne))
    return shuffle(jeStufe.flat()).slice(0, anzahl)
  }
  const used = new Set(ohne.map(upper))
  const pool = FUENFER.filter((e) => WORT_STUFEN[stufe](e) && !used.has(e.w) && !gesperrt(e.w)).map((e) => e.w)
  return shuffle(pool).slice(0, anzahl)
}

// ---------- Buchstabenrad ----------

const fitting = (center, letters) => {
  const c = bit(center)
  return LANGE.filter((e) => e.m & c && !(e.m & ~letters) && !gesperrt(e.w))
}

/** Solutions (common enough), rarer «maybe» words and the words using all seven letters. */
export function rad(center, outer, minZipf = 3.0) {
  center = upper(center)
  outer = upper(outer)
  if (center.length !== 1 || outer.length !== 6 || new Set(center + outer).size !== 7 || !isWord(center + outer)) {
    throw new Error("Es braucht 1 Buchstaben in der Mitte und 6 verschiedene aussen.")
  }
  const letters = maskOf(center + outer)
  const all = fitting(center, letters)
  const words = all.filter((e) => e.z >= minZipf).map((e) => e.w).sort(byGerman)
  return {
    center,
    outer,
    words,
    maybe: all.filter((e) => e.z < minZipf).map((e) => e.w).sort(byGerman),
    full: words.filter((w) => maskOf(w) === letters),
  }
}

const anzahl = (center, letters, minZipf) => fitting(center, letters).filter((e) => e.z >= minZipf).length

/** For a word with seven different letters: how many solutions each center gives. */
export function mitten(word, minZipf = 3.0) {
  const letters = [...new Set(upper(word))].join("")
  if (letters.length !== 7 || !isWord(letters)) throw new Error(`${upper(word)} hat ${letters.length} verschiedene Buchstaben, es braucht 7.`)
  return [...letters].map((c) => ({ center: c, outer: letters.replace(c, ""), count: anzahl(c, maskOf(letters), minZipf) }))
}

/** How much of the goal (60 % of the solutions, as in the blog) common words cover. Easy: top third of 300 wheels, hard: bottom tenth. */
export function radStufe(words) {
  if (!words.length) return ""
  const share = words.filter((word) => (ZIPF.get(word) ?? 0) >= 4).length / Math.ceil((words.length * 3) / 5)
  return share >= 0.68 ? "einfach" : share >= 0.4 ? "mittel" : "schwer"
}

/** Letters of a common word with exactly seven different ones, a center giving 15 to 60 words. */
export function radVorschlaege(n = 3, minZipf = 3.0, stufe = "") {
  const seeds = shuffle(LANGE.filter((e) => e.z >= 3.5 && new Set(e.w).size === 7 && !gesperrt(e.w)))
  const found = []
  for (const seed of seeds) {
    const letters = [...new Set(seed.w)].join("")
    const centers = [...letters].filter((c) => {
      const count = anzahl(c, seed.m, minZipf)
      return count >= 15 && count <= 60
    })
    if (centers.length) {
      const center = pick(centers)
      const wheel = rad(center, letters.replace(center, ""), minZipf)
      if (!stufe || radStufe(wheel.words) === stufe) found.push({ from: seed.w, ...wheel })
    }
    if (found.length === n) break
  }
  return found
}

// ---------- Sudoku ----------

const PEERS = Array.from({ length: 81 }, (_, i) =>
  Array.from({ length: 81 }, (_, j) => j).filter((j) => j !== i && (Math.floor(j / 9) === Math.floor(i / 9) || j % 9 === i % 9 ||
    (Math.floor(j / 27) === Math.floor(i / 27) && Math.floor((j % 9) / 3) === Math.floor((i % 9) / 3)))))

const ROW = Array.from({ length: 81 }, (_, i) => Math.floor(i / 9))
const COL = Array.from({ length: 81 }, (_, i) => i % 9)
const BOX = Array.from({ length: 81 }, (_, i) => Math.floor(i / 27) * 3 + Math.floor((i % 9) / 3))
const BITS = Array.from({ length: 512 }, (_, mask) => mask.toString(2).split("1").length - 1)

/** Count solutions up to `limit`; fills `grid` (0 = empty) with the first one found. */
export function solve(grid, limit, random = false) {
  // One bit per digit already used in each row, column and box: far faster than scanning the peers.
  const rows = Array(9).fill(0), cols = Array(9).fill(0), boxes = Array(9).fill(0)
  const flip = (i, bit) => { rows[ROW[i]] ^= bit; cols[COL[i]] ^= bit; boxes[BOX[i]] ^= bit }
  const empty = []
  grid.forEach((d, i) => (d ? flip(i, 1 << (d - 1)) : empty.push(i)))
  const search = (left, wanted) => {
    if (!left) return 1
    // Fill the cell with the fewest choices first; it is moved to the end of the open part of `empty`.
    let best = 0, free = 0, fewest = 10
    for (let k = 0; k < left && fewest > 1; k++) {
      const i = empty[k]
      const mask = 511 & ~(rows[ROW[i]] | cols[COL[i]] | boxes[BOX[i]])
      if (BITS[mask] < fewest) [best, free, fewest] = [k, mask, BITS[mask]]
    }
    const cell = empty[best]
    empty[best] = empty[left - 1]
    empty[left - 1] = cell
    let digits = [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((d) => free & (1 << (d - 1)))
    if (random) digits = shuffle(digits)
    let total = 0
    for (const d of digits) {
      grid[cell] = d
      flip(cell, 1 << (d - 1))
      total += search(left - 1, wanted - total)
      flip(cell, 1 << (d - 1))
      if (total >= wanted) return total
    }
    grid[cell] = 0
    return total
  }
  return search(empty.length, limit)
}

/** A Sudoku with exactly one solution and about `target` givens. "" = empty. */
export function sudoku(target = 28) {
  const full = Array(81).fill(0)
  solve(full, 1, true)
  let givens = [...full]
  for (const i of shuffle([...Array(81).keys()])) {
    if (givens.filter(Boolean).length <= target) break
    const trial = givens.map((d, j) => (j === i ? 0 : d))
    if (solve([...trial], 2) === 1) givens = trial
  }
  return givens.map((d) => (d ? String(d) : ""))
}

/**
 * Fills `grid` with the two simple rules: one digit fits a cell; with `places`, also one cell fits a digit.
 * Returns the digits still possible per cell.
 */
function fillSimple(grid, places) {
  const units = [0, 1, 2].flatMap((kind) => Array.from({ length: 9 }, (_, n) => [...Array(81).keys()].filter((i) =>
    [Math.floor(i / 9), i % 9, Math.floor(i / 27) * 3 + Math.floor((i % 9) / 3)][kind] === n)))
  for (;;) {
    const free = grid.map((v, i) => (v ? [] : [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((d) => !PEERS[i].some((j) => grid[j] === d))))
    let cell = free.findIndex((f) => f.length === 1)
    let digit = free[cell]?.[0]
    for (let u = 0; places && cell < 0 && u < units.length; u++) {
      for (let d = 1; cell < 0 && d <= 9; d++) {
        const fits = units[u].filter((i) => free[i].includes(d))
        if (fits.length === 1) [cell, digit] = [fits[0], d]
      }
    }
    if (cell < 0) return free
    grid[cell] = digit
  }
}

function loesbar(givens, places) {
  const grid = givens.map(Number)
  fillSimple(grid, places)
  return grid.every(Boolean)
}

// ---------- Sudoku: how a person solves it ----------

const HOUSES = [ROW, COL, BOX].flatMap((kind) => Array.from({ length: 9 }, (_, n) => [...Array(81).keys()].filter((i) => kind[i] === n)))
const LINES = [HOUSES.slice(0, 9), HOUSES.slice(9, 18)]
const DIGITS = [1, 2, 3, 4, 5, 6, 7, 8, 9]
const combos = (list, n, from = 0) => (n === 0 ? [[]] : list.slice(from).flatMap((x, k) => combos(list, n - 1, from + k + 1).map((rest) => [x, ...rest])))

/**
 * Solves like a person, always with the easiest technique that gets further, never guessing.
 * Counts how often each harder one was needed. `solved` false = needs more than these.
 */
export function sudokuTechniken(givens) {
  const { grid, used } = logik(givens.map(Number))
  // ponytail: fixed weights, no chains or wings; what needs them counts as guessing.
  return { ...used, solved: grid.every(Boolean), score: used.locked + 3 * used.subset + 10 * used.fish }
}

function logik(givens) {
  const grid = Array(81).fill(0)
  const can = Array(81).fill(511) // candidate digits per cell, one bit each
  const put = (i, d) => {
    grid[i] = d
    can[i] = 0
    for (const j of PEERS[i]) can[j] &= ~(1 << (d - 1))
  }
  givens.forEach((g, i) => g && put(i, g))
  const where = (cells, d) => cells.filter((i) => can[i] & (1 << (d - 1)))
  const drop = (cells, mask) => cells.reduce((hit, i) => {
    if (!(can[i] & mask)) return hit
    can[i] &= ~mask
    return true
  }, false)

  const single = () => {
    const i = can.findIndex((mask) => BITS[mask] === 1)
    if (i >= 0) return put(i, Math.log2(can[i]) + 1) ?? true
    return HOUSES.some((house) => DIGITS.some((d) => {
      const fits = where(house, d)
      return fits.length === 1 && (put(fits[0], d) ?? true)
    }))
  }
  // A digit's places in one house all lie in another: it goes from the rest of that one.
  const locked = () => HOUSES.some((a) => DIGITS.some((d) => {
    const fits = where(a, d)
    return fits.length > 1 && HOUSES.some((b) => b !== a && fits.every((i) => b.includes(i)) && drop(b.filter((i) => !fits.includes(i)), 1 << (d - 1)))
  }))
  // n cells that share n digits (naked), or n digits that only fit n cells (hidden).
  const subset = () => [2, 3, 4].some((n) => HOUSES.some((house) => {
    const open = house.filter((i) => can[i])
    if (open.length <= n) return false
    return combos(open, n).some((cells) => {
      const mask = cells.reduce((m, i) => m | can[i], 0)
      return BITS[mask] === n && drop(open.filter((i) => !cells.includes(i)), mask)
    }) || combos(DIGITS.filter((d) => where(open, d).length), n).some((digits) => {
      const mask = digits.reduce((m, d) => m | (1 << (d - 1)), 0)
      const cells = open.filter((i) => can[i] & mask)
      return cells.length === n && drop(cells, 511 & ~mask)
    })
  }))
  // X-Wing and Swordfish: n rows with a digit only in the same n columns (or the other way round).
  const fish = () => [2, 3].some((n) => [0, 1].some((side) => DIGITS.some((d) => {
    const lines = LINES[side].filter((line) => where(line, d).length > 1 && where(line, d).length <= n)
    return combos(lines, n).some((base) => {
      const cells = base.flatMap((line) => where(line, d))
      const cover = LINES[1 - side].filter((line) => cells.some((i) => line.includes(i)))
      return cover.length === n && drop(cover.flat().filter((i) => !cells.includes(i)), 1 << (d - 1))
    })
  })))

  const used = { locked: 0, subset: 0, fish: 0 }
  for (;;) {
    if (single()) continue
    if (locked()) used.locked++
    else if (subset()) used.subset++
    else if (fish()) used.fish++
    else break
  }
  return { grid, can, used }
}

/** Guesses still needed where all techniques are stuck (every branch, so it also proves uniqueness). */
export function sudokuRaten(givens) {
  const { grid, can } = logik(givens.map(Number))
  let best = -1
  for (let i = 0; i < 81; i++) if (!grid[i] && (best < 0 || BITS[can[i]] < BITS[can[best]])) best = i
  if (best < 0) return 0
  return DIGITS.filter((d) => can[best] & (1 << (d - 1))).reduce((sum, d) => sum + 1 + sudokuRaten(grid.map((v, i) => (i === best ? d : v))), 0)
}

/** A neighbour of a Sudoku: a few solution digits added, then again as much removed as possible. */
function variante(givens) {
  const full = givens.map(Number)
  solve(full, 1)
  let next = givens.map(Number)
  for (const i of shuffle([...Array(81).keys()].filter((i) => !next[i])).slice(0, 3)) next[i] = full[i]
  for (const i of shuffle([...Array(81).keys()].filter((i) => next[i]))) {
    const trial = next.map((d, j) => (j === i ? 0 : d))
    if (solve([...trial], 2) === 1) next = trial
  }
  return next.map((d) => (d ? String(d) : ""))
}

/** True if rating `a` beats `b`: most guessing first, then most advanced steps. */
export const haerter = (a, b) => !b || a.raten > b.raten || (a.raten === b.raten && a.score > b.score)

/**
 * Searches for `ms` milliseconds for the hardest Sudoku: most guessing first, then most advanced steps.
 * Half of the tries vary the hardest so far, which on average gets further than random ones alone.
 */
export async function sudokuUltra(ms = 15000) {
  const end = Date.now() + ms
  let best = null
  let start = null // hardest of the current climb; restarted when it stops improving
  let stale = 0
  let count = 0
  let paused = Date.now()
  do {
    const fresh = !start || stale > 300
    if (fresh) stale = 0
    const givens = fresh || count % 2 ? sudoku(17) : variante(start.givens) // 17 = remove everything that can be removed
    const found = { givens, raten: sudokuRaten(givens), ...sudokuTechniken(givens) }
    count++
    if (fresh || haerter(found, start)) [start, stale] = [found, 0]
    else stale++
    if (haerter(found, best)) best = found
    if (Date.now() - paused > 50) {
      await new Promise((resolve) => setTimeout(resolve)) // keeps the page responsive
      paused = Date.now()
    }
  } while (Date.now() < end)
  return { ...best, count }
}

/** By what a person needs: one digit per cell, then also one cell per digit, then harder techniques. */
export function sudokuMessen(givens) {
  if (loesbar(givens, false)) return "einfach"
  if (loesbar(givens, true)) return "mittel"
  return sudokuTechniken(givens).solved ? "schwer" : "extrem" // extrem: beyond these, never generated
}

export function sudokuStufe(stufe = "mittel") {
  // 17 = remove everything that can be removed. Hard also needs more than one or two advanced steps.
  const target = { einfach: 38, mittel: 28, schwer: 17 }[stufe]
  for (;;) {
    const givens = sudoku(target)
    if (stufe !== "schwer") {
      if (sudokuMessen(givens) === stufe) return givens
      continue
    }
    const rating = sudokuTechniken(givens)
    if (rating.solved && rating.score >= 6) return givens
  }
}

// ---------- Roter Faden ----------

export const touches = (a, b) => a !== b && Math.abs((a % COLS) - (b % COLS)) <= 1 && Math.abs(Math.floor(a / COLS) - Math.floor(b / COLS)) <= 1
const neighbours = (size) => Array.from({ length: size }, (_, a) => [...Array(size).keys()].filter((b) => touches(a, b)))

/** Random simple paths of `length` cells from `start` through free cells. */
function* paths(start, length, free, nb) {
  const path = [start]
  function* walk() {
    if (path.length === length) {
      yield [...path]
      return
    }
    for (const n of shuffle(nb[path.at(-1)].filter((n) => free.has(n) && !path.includes(n)))) {
      path.push(n)
      yield* walk()
      path.pop()
    }
  }
  yield* walk()
}
function* take(gen, n) {
  for (const item of gen) {
    if (n-- <= 0) return
    yield item
  }
}

/** Every patch of free cells must be a sum of some remaining word lengths. */
function fillable(free, lengths, nb) {
  let sums = new Set([0])
  for (const n of lengths) sums = new Set([...sums, ...[...sums].map((s) => s + n)])
  const left = new Set(free)
  for (const first of free) {
    if (!left.has(first)) continue
    left.delete(first)
    const stack = [first]
    let size = 0
    while (stack.length) {
      const cell = stack.pop()
      size++
      for (const n of nb[cell]) if (left.has(n)) { left.delete(n); stack.push(n) }
    }
    if (!sums.has(size)) return false
  }
  return true
}

/** Like countPlacements in the blog: different cell sets that spell the word, up to 2. */
export function countPlacements(letters, word, nb = neighbours(letters.length)) {
  const found = new Set()
  const walk = (path) => {
    if (found.size > 1) return
    if (path.length === word.length) {
      found.add([...path].sort((a, b) => a - b).join(","))
      return
    }
    const cells = path.length ? nb[path.at(-1)] : letters.keys()
    for (const cell of cells) if (letters[cell] === word[path.length] && !path.includes(cell)) walk([...path, cell])
  }
  walk([])
  return found.size
}

/** Cover all free cells with the words; the lowest free cell is an end of some word.
 *  A word that fits twice still fits twice once more letters are in, so that prunes early. */
function fill(free, words, nb, deadline, letters, placed) {
  if (!words.length) return {}
  if (Date.now() > deadline) return null
  const start = Math.min(...free)
  for (const word of shuffle([...new Set(words)])) {
    const rest = [...words]
    rest.splice(rest.indexOf(word), 1)
    for (const path of take(paths(start, word.length, free, nb), 12)) {
      const left = new Set([...free].filter((c) => !path.includes(c)))
      if (!fillable(left, rest.map((w) => w.length), nb)) continue
      for (const cells of shuffle([path, [...path].reverse()])) {
        cells.forEach((cell, i) => (letters[cell] = word[i]))
        if ([...placed, word].every((w) => countPlacements(letters, w, nb) === 1)) {
          const done = fill(left, rest, nb, deadline, letters, [...placed, word])
          if (done) return { [word]: cells, ...done }
        }
        cells.forEach((cell) => (letters[cell] = ""))
      }
    }
  }
  return null
}

/** Why these words cannot make a field, or null. */
export function problem(thread, others) {
  const words = [thread, ...others]
  const size = words.join("").length
  if (size % COLS || size / COLS < 4 || size / COLS > 8) return `${size} Buchstaben, es braucht 24, 30, 36, 42 oder 48.`
  if (words.length > 16 || new Set(words).size !== words.length) return "Höchstens 16 Wörter, keines doppelt."
  if (words.some((w) => w.length < 3 || !isWord(w))) return "Nur Buchstaben, Wörter ab drei Buchstaben."
  return null
}

/** Common words that can be laid too, so you can spot ones that fit the theme. */
function aufDemFeld(letters, nb, own) {
  const pairs = new Set(letters.flatMap((l, a) => nb[a].map((b) => l + letters[b])))
  return LANGE.filter(({ w, z }) => z >= 3 && !gesperrt(w) && !own.some((o) => o.includes(w))
    && [...w].slice(1).every((c, i) => pairs.has(w[i] + c)) && countPlacements(letters, w, nb))
    .map(({ w }) => w).sort(byGerman)
}

// How long to keep improving the first field that fits, and how many touching words are re-laid each step.
const BESSER_MS = 2000
const NEU_LEGEN = 3

/** Penalty of a field, lower is better: every other word costs, a common one more than a rare one
 *  (Zipf 3, the rarest listed, costs 1; Zipf 6 costs 4). */
export const punkte = (auch) => Math.round(auch.reduce((sum, word) => sum + ZIPF.get(word) - 2, 0))

/** Ruin and recreate: pull out a few touching words, lay them again, keep the field if its penalty
 *  is not higher than before. The thread stays where it is. */
function verbessern(start, own, tabu, nb, deadline) {
  let best = start
  while (Date.now() < deadline) {
    const [thread, ...rest] = best.words
    const group = [shuffle([...rest])[0]]
    while (group.length < NEU_LEGEN) {
      const near = new Set(group.flatMap((g) => g.cells.flatMap((c) => nb[c])))
      const next = shuffle(rest.filter((x) => !group.includes(x) && x.cells.some((c) => near.has(c))))[0]
      if (!next) break
      group.push(next)
    }
    const keep = [thread, ...rest.filter((x) => !group.includes(x))]
    const letters = Array(nb.length).fill("")
    for (const x of keep) x.cells.forEach((c, i) => (letters[c] = x.word[i]))
    const free = new Set(group.flatMap((g) => g.cells))
    const placed = fill(free, group.map((g) => g.word), nb, Math.min(deadline, Date.now() + 200), letters, keep.map((x) => x.word))
    if (!placed || tabu.some((v) => countPlacements(letters, v, nb))) continue
    const auch = aufDemFeld(letters, nb, own)
    if (punkte(auch) > punkte(best.auch)) continue
    const words = own.map((w) => ({ word: w, cells: placed[w] ?? keep.find((x) => x.word === w).cells }))
    best = { words, auch }
  }
  return best
}

/** Lays out the words; the thread (first word) runs edge to edge, each word fits only one way.
 *  Improves the first field found towards few and rare other words.
 *  `verboten`: words that must not be layable; parts of your own words are ignored, they always are. */
export function roterFaden(thread, others, seconds = 15, verboten = []) {
  const own = [thread, ...others]
  const tabu = verboten.filter((v) => !own.some((o) => o.includes(v)))
  const size = thread.length + others.join("").length
  const rows = size / COLS
  const nb = neighbours(size)
  const all = new Set(nb.keys())
  const deadline = Date.now() + seconds * 1000
  while (Date.now() < deadline) {
    const across = Math.random() < 0.5
    const start = across ? Math.floor(Math.random() * rows) * COLS : Math.floor(Math.random() * COLS)
    for (const path of take(paths(start, thread.length, all, nb), 50)) {
      const spanned = new Set(path.map((c) => (across ? c % COLS : Math.floor(c / COLS))))
      if (!spanned.has(0) || !spanned.has(across ? COLS - 1 : rows - 1)) continue
      const free = new Set([...all].filter((c) => !path.includes(c)))
      if (!fillable(free, others.map((w) => w.length), nb)) continue
      const letters = Array(size).fill("")
      path.forEach((cell, i) => (letters[cell] = thread[i]))
      if (countPlacements(letters, thread, nb) > 1) continue
      const placed = fill(free, others, nb, Math.min(deadline, Date.now() + 3000), letters, [thread])
      if (placed && !tabu.some((v) => countPlacements(letters, v, nb))) {
        const words = [{ word: thread, cells: path }, ...others.map((w) => ({ word: w, cells: placed[w] }))]
        const first = { words, auch: aufDemFeld(letters, nb, own) }
        return verbessern(first, own, tabu, nb, Math.min(deadline, Date.now() + BESSER_MS))
      }
    }
  }
  return null
}

const FADEN_ARTEN = ["Allgemeinwissen", "Oberbegriff", "Fachgebiet"]
const FADEN_VERSUCH = 4 // seconds for one choice of words before trying another

/** The thread a category gives: its name in one piece («Schweizer Seen» > SCHWEIZERSEEN), or "" if it is not fit for one. */
export function fadenWort(k) {
  const word = upper(k.name).replace(/[ ,-]/g, "")
  return FADEN_ARTEN.includes(k.art) && word.length >= 5 && word.length <= 15 && isWord(word) ? word : ""
}

/** Random words that fill 4 to 8 rows together with the thread, large fields first, or null.
 *  No word is part of another: it could be laid twice. A thread too short to cross the field gets fewer rows. */
export function fadenAuswahl(thread, words) {
  const usable = shuffle(words.filter((w) => w.length >= 4 && w.length <= 12 && isWord(w) && !gesperrt(w) && !thread.includes(w) && !w.includes(thread)))
  const search = (from, left, chosen) => {
    if (!left) return chosen.length >= 3 ? chosen : null
    if (chosen.length === 8) return null
    for (let i = from; i < usable.length; i++) {
      const word = usable[i]
      if (word.length > left || chosen.some((c) => c.includes(word) || word.includes(c))) continue
      const done = search(i + 1, left - word.length, [...chosen, word])
      if (done) return done
    }
    return null
  }
  for (const size of [...shuffle([36, 42, 48]), 30, 24]) {
    const crosses = thread.length >= Math.min(COLS, size / COLS)
    const chosen = crosses && size > thread.length ? search(0, size - thread.length, []) : null
    if (chosen) return chosen
  }
  return null
}

/** A whole puzzle from a category: {theme, hinweis, words, auch, nicht}, or null. Its unused words from four letters up (`nicht`) cannot be laid. */
export function fadenAusKategorie(k, seconds = 15) {
  const thread = fadenWort(k)
  const deadline = Date.now() + seconds * 1000
  while (thread && Date.now() < deadline) {
    const others = fadenAuswahl(thread, k.words)
    if (!others) return null
    const nicht = k.words.filter((w) => w.length >= 4 && ![thread, ...others].some((o) => o.includes(w)))
    const board = roterFaden(thread, others, Math.min(FADEN_VERSUCH, (deadline - Date.now()) / 1000), nicht)
    if (board) return { theme: k.name, hinweis: HINWEISE[k.name] ?? "", nicht, ...board }
  }
  return null
}

// ---------- Kategorien ----------

/** kategorien.js as a list: {art, name, note, words}; note 3 = very good puzzle group, 2 = usable. */
export const kategorienLesen = (text) => text.split("\n").map((line) => {
  const [art, name, note, words] = line.split("|")
  return { art, name, note: Number(note), words: words.split(" ") }
})

/** Categories of one kind whose name contains the text or that hold exactly this word; names that start with it first, then the best. */
export function kategorienSuchen(list, text = "", art = "") {
  const query = upper(text)
  const rank = (k) => {
    const name = upper(k.name)
    return name === query ? 0 : name.startsWith(query) ? 1 : k.words.includes(query) ? 2 : name.includes(query) ? 3 : 4
  }
  return list.filter((k) => !art || k.art === art).map((k) => ({ k, r: query ? rank(k) : 0 })).filter(({ r }) => r < 4)
    .sort((a, b) => a.r - b.r || b.k.note - a.k.note || byGerman(a.k.name, b.k.name)).map(({ k }) => k)
}

// ---------- Vierergruppen ----------

export function lesen(text) {
  return text.split("\n").filter((line) => line.trim() && !line.trim().startsWith("#")).map((line) => {
    const at = line.indexOf(":")
    const name = line.slice(0, at).trim()
    const words = [...new Set(line.slice(at + 1).split(",").map(upper).filter(Boolean))]
    if (at < 0 || words.length < 4 || !name || name.length > 80) throw new Error(`Zeile braucht «Name: vier oder mehr Wörter»: ${line}`)
    return { name, words }
  })
}

/** Four groups, taken from the front of the pool, each with at least four words that fit none of the others.
 *  At most one of each `sorte` (only suggested groups have one). */
function vierGruppen(pool, alleWoerter) {
  const eigene = (group, others) => group.words.filter((word) => !others.some((o) => o !== group && alleWoerter(o).has(word)))
  let chosen = []
  for (const group of pool) {
    if (group.sorte && chosen.some((g) => g.sorte === group.sorte)) continue
    const next = [...chosen, group]
    if (next.every((g) => eigene(g, next).length >= 4)) chosen = next
    if (chosen.length === 4) return chosen.map((g) => ({ name: g.name, sorte: g.sorte, words: shuffle(eigene(g, chosen)).slice(0, 4) }))
  }
  return null
}

/** Puzzles of four groups each (no group twice), and the names left over. No word of a puzzle fits a second group,
 *  as far as the pool and `kategorien` (groups of the same name there) know. */
export function zusammenstellen(text, kategorien = []) {
  let pool = shuffle(lesen(text))
  const bekannt = new Map(kategorien.map((k) => [k.name, k.words]))
  const sets = new Map(pool.map((g) => [g, new Set([...g.words, ...(bekannt.get(g.name) ?? [])])]))
  const puzzles = []
  for (let groups; (groups = vierGruppen(pool, (g) => sets.get(g))); ) {
    puzzles.push(groups)
    pool = pool.filter((g) => !groups.some((x) => x.name === g.name))
  }
  return { puzzles, rest: pool.map((g) => g.name) }
}

// A category lists its typical words first; only these go into the pool or, fewer still, into a suggested puzzle.
export const POOL_WOERTER = 12
const VORSCHLAG_WOERTER = 8

const SORTEN = ["Wissen", "Synonyme", "Doppelsinn", "Wortspiel"] // from easy to tricky

/** Which of the four parts of a puzzle a category can be. */
function gruppenSorte({ art, name }) {
  if (art === "Synonyme" || /^(Andere Wörter|Umgangssprachlich) für/.test(name)) return "Synonyme"
  if (["Vor …", "Nach …", "Wortspiel"].includes(art) || /^(Passt hinter|Ergänzt mit)/.test(name)) return "Wortspiel"
  return art === "Um die Ecke" || /^(Hat|Kann|Ist) /.test(name) ? "Doppelsinn" : "Wissen"
}

/** Whole puzzles from the very good categories: knowledge, synonyms, double meaning and wordplay, one group each, no group twice.
 *  No word fits a second group of its puzzle. */
export function gruppenVorschlaege(kategorien, anzahl = 3) {
  let pool = shuffle(kategorien.filter((k) => k.note === 3)).map((k) => ({
    ...k, sorte: gruppenSorte(k), alle: new Set(k.words), words: k.words.filter((word) => !gesperrt(word)).slice(0, VORSCHLAG_WOERTER),
  }))
  const puzzles = []
  while (puzzles.length < anzahl) {
    const groups = vierGruppen(pool, (g) => g.alle)
    if (!groups) break
    puzzles.push(SORTEN.map((sorte) => groups.find((g) => g.sorte === sorte)))
    pool = pool.filter((g) => !groups.some((x) => x.name === g.name))
  }
  return { puzzles, rest: [] }
}

// ---------- Kreuzworträtsel ----------

function kreuzwortBauen(words, target) {
  const cells = new Map()
  const placed = []
  const at = (r, c) => cells.get(`${r},${c}`) ?? null

  function canPlace(word, r, c, dir) {
    const dr = dir, dc = 1 - dir
    if (at(r - dr, c - dc) !== null || at(r + dr * word.length, c + dc * word.length) !== null) return false
    let cross = 0
    for (let i = 0; i < word.length; i++) {
      const cr = r + dr * i, cc = c + dc * i, ex = at(cr, cc)
      if (ex !== null) { if (ex !== word[i]) return false; cross++ }
      else if (at(cr + dc, cc + dr) !== null || at(cr - dc, cc - dr) !== null) return false
    }
    return !placed.length || cross > 0
  }

  function place(word, r, c, dir) {
    const dr = dir, dc = 1 - dir
    for (let i = 0; i < word.length; i++) cells.set(`${r + dr * i},${c + dc * i}`, word[i])
    placed.push({ word, r, c, dir })
  }

  let bndR = [0, 0], bndC = [0, words[0].length - 1]
  place(words[0], 0, 0, 0)
  for (let wi = 1; wi < words.length && placed.length < target; wi++) {
    const word = words[wi]
    if (placed.some((p) => p.word === word)) continue
    let best = null, bestScore = -Infinity
    for (const p of placed) {
      const nd = 1 - p.dir, pdr = p.dir, pdc = 1 - p.dir, ndr = nd, ndc = 1 - nd
      for (let pi = 0; pi < p.word.length; pi++) {
        for (let wi2 = 0; wi2 < word.length; wi2++) {
          if (word[wi2] !== p.word[pi]) continue
          const sr = p.r + pdr * pi - ndr * wi2, sc = p.c + pdc * pi - ndc * wi2
          if (!canPlace(word, sr, sc, nd)) continue
          let cross = 0
          for (let k = 0; k < word.length; k++) if (at(sr + ndr * k, sc + ndc * k) !== null) cross++
          const endR = sr + ndr * (word.length - 1), endC = sc + ndc * (word.length - 1)
          const area = (Math.max(bndR[1], sr, endR) - Math.min(bndR[0], sr, endR) + 1) * (Math.max(bndC[1], sc, endC) - Math.min(bndC[0], sc, endC) + 1)
          const score = cross * 1000 - area
          if (score > bestScore) { best = { r: sr, c: sc, dir: nd, endR, endC }; bestScore = score }
        }
      }
    }
    if (best) {
      place(word, best.r, best.c, best.dir)
      bndR = [Math.min(bndR[0], best.r, best.endR), Math.max(bndR[1], best.r, best.endR)]
      bndC = [Math.min(bndC[0], best.c, best.endC), Math.max(bndC[1], best.c, best.endC)]
    }
  }
  return placed.length >= Math.min(4, target) ? { placed, cells, total: placed.length } : null
}

/** Crossword with `anzahl` random words. Returns {grid, nums, across, down, rows, cols} or null. */
export function kreuzwort(anzahl = 12) {
  const pool = LANGE.filter((e) => e.z >= 3.0 && e.w.length >= 3 && e.w.length <= 12 && !gesperrt(e.w))
  let best = null
  const deadline = Date.now() + 5000
  while (Date.now() < deadline) {
    const words = shuffle(pool).slice(0, anzahl * 5).map((e) => e.w).sort((a, b) => b.length - a.length)
    const r = kreuzwortBauen(words, anzahl)
    if (r && (!best || r.total > best.total)) best = r
    if (best && best.total >= anzahl) break
  }
  if (!best) return null
  const { placed, cells } = best
  let minR = Infinity, maxR = -Infinity, minC = Infinity, maxC = -Infinity
  for (const k of cells.keys()) {
    const [r, c] = k.split(",").map(Number)
    if (r < minR) minR = r; if (r > maxR) maxR = r
    if (c < minC) minC = c; if (c > maxC) maxC = c
  }
  const rows = maxR - minR + 1, cols = maxC - minC + 1
  const grid = Array.from({ length: rows }, () => Array(cols).fill(null))
  for (const [k, letter] of cells) {
    const [r, c] = k.split(",").map(Number)
    grid[r - minR][c - minC] = letter
  }
  const adj = placed.map((p) => ({ ...p, r: p.r - minR, c: p.c - minC }))
  const startSet = new Set(adj.map((p) => `${p.r},${p.c}`))
  const nums = Array.from({ length: rows }, () => Array(cols).fill(0))
  let n = 0
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) if (startSet.has(`${r},${c}`)) nums[r][c] = ++n
  const across = adj.filter((p) => !p.dir).map((p) => ({ num: nums[p.r][p.c], word: p.word })).sort((a, b) => a.num - b.num)
  const down = adj.filter((p) => p.dir).map((p) => ({ num: nums[p.r][p.c], word: p.word })).sort((a, b) => a.num - b.num)
  return { grid, nums, across, down, rows, cols }
}
