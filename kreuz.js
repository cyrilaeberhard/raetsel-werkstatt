// Crossword with dense blocks of letters: every run of two or more letters, across and down, is a word.
import { ABC, LANGE, gesperrt, isWord, kategorienSuchen, shuffle, upper } from "./werkstatt.js"

// daten.js starts at four letters; of the three-letter words in wortschatz.tsv, the ones most people know. test.mjs checks them.
const DREI_LEICHT = `AAL AAS ABT ACH AHA AKT ALB ALM ALT AMT ARM ART ASS AST AUE AXT BAD BAR BAU BIO BOA BUB BUG BUS BÄR DOM DUO DUR
EHE EID EIS ELF ERZ FAN FEE FIT GAS GEL GEN GIN GUT HAI HEU HOF HUT JOB KAI KIT KUH KUR LAB LAU LEE LOB LOK LOS
MAI MUS MUT NAH NEU NIE NOT NUN NUR ODE OFT OHR OPA OMA ORT OST PIN POL POP PUR RAD RAR RAT REH ROH ROT RUF RUM
SEE SKI SOG TAG TAL TAT TAU TEE TOD TON TOR TOT TÜR UFO UHR UHU ULK UNI UNO WEG WUT ZAR ZEH ZOO ZUG ÄRA ÖDE ÖKO
SÜD TYP GAG RUH EGO ABO ECK EMU GNU LID MET MOB SET SOL TOP ENG AHN BOX CUP GAU JET JOD JUX KAP KID KOT KÜR LOG
MOL ÖSE ÖLE PIK PUB RAP REN SUD TAB WAL WEH WOK ZEN ZÄH ÄON FAX LUV KAT KLO HIT APP MIX ABC BON SPA DEO DIA ION
ALP OHM PAD GIG FÖN HUF KOI FIX RAU BÖS FAD HUB WAU BUH MÄR`.split(/\s+/)
// Two letters: everyday words and abbreviations, and the symbols of the chemical elements.
const ZWEI_WORT = `AB AH AM AN DA DU EH EI ER ES HA IM IN JA JE NA OB OH ÖL SO UM UR WO ZU CD DJ EU IQ KI KO OK PC TV UV WC WM ÖV`.split(/\s+/)
const ELEMENTE = `HE LI BE NE NA MG AL SI CL AR CA SC TI CR MN FE CO NI CU ZN GA GE AS SE BR KR RB SR ZR NB MO TC RU RH PD AG CD
IN SN SB TE XE CS BA LA CE PR ND PM SM EU GD TB DY HO ER TM YB LU HF TA RE OS IR PT AU HG TL PB BI PO AT RN FR RA AC TH PA NP
PU AM CM BK CF ES FM MD NO LR RF DB SG BH HS MT DS RG CN NH FL MC LV TS OG`.split(/\s+/)
export const ZWEI = [...new Set([...ZWEI_WORT, ...ELEMENTE])]
// Only for mittel and schwer.
const DREI_SCHWER = `YAK YEN ORK HAG LEU KAR BÖE ERG FES FEZ OLM KEA RHO PSI PHI ETA ÖRE CIS FIS GIS LUX YIN JUS KOR SAX AVE ADE ALE
JÄH LAX VIF ARA AIS DIS ASI AUA`.split(/\s+/)
export const DREI = [...DREI_LEICHT, ...DREI_SCHWER]
/** Filler words from four letters on: no inflected forms, as you need a clue for each. The levels share some short
 *  words, else the grids hardly fill. */
export const STUFEN = {
  leicht: (e) => e.g && (e.z >= 3.5 || (e.z >= 3.1 && e.w.length === 4)),
  mittel: (e) => e.g && e.z >= 2.8 && (e.z < 3.5 || e.w.length === 4),
  schwer: (e) => e.g && e.z >= 2.7 && (e.z < 2.8 || (e.z < 3.5 && e.w.length <= 5) || (e.z < 4 && e.w.length === 4)),
}
/** Most words the page offers: with more, most searches find nothing. */
export const MAX_WOERTER = 150
const MAX_FUELL = 8 // longest filler word; theme words may span the grid
const ZWEI_ANTEIL = 0.05 // at most this share of two-letter words
const DREI_ANTEIL = 0.2 // more three-letter words than this share cost points, but are possible
const GROSS = 30 // above this many words, grids need fewer crossings to fill
// Grid cells per word, gives blocks like in a newspaper. Small grids need more room for longer words.
const felderProWort = (anzahl) => (anzahl > GROSS ? 2.8 : 3.2)

/** Words for a theme: your own (separated by commas), or those of the categories that match best. {name, words} */
export function themaWoerter(kategorien, text) {
  const passend = (words, ab = 3) => [...new Set(words.map(upper))].filter((x) => x.length >= ab && isWord(x) && !gesperrt(x))
  if (text.includes(",")) return { name: "eigene Wörter", words: passend(text.split(","), 2) }
  const query = upper(text)
  const wissen = kategorien.filter((k) => ["Oberbegriff", "Allgemeinwissen", "Fachgebiet", "Um die Ecke"].includes(k.art))
  const hits = kategorienSuchen(wissen, query)
  const named = hits.filter((k) => upper(k.name) === query)
  const enough = named.flatMap((k) => k.words).length >= 25
  const chosen = enough ? named : [...named, ...hits.filter((k) => !named.includes(k) && upper(k.name).split(/[^A-ZÄÖÜ]+/).some((x) => x.startsWith(query)))]
  const used = chosen.length ? chosen : hits.slice(0, 1) // no name matches: a category that holds the word
  if (!used.length) throw new Error(`Kein Thema «${text}» gefunden. Anderes Wort versuchen oder eigene Wörter mit Komma eingeben.`)
  return { name: [...new Set(used.map((k) => k.name))].slice(0, 3).join(", "), words: passend(used.flatMap((k) => k.words)) }
}

/** All runs of white cells: lists of cell numbers, across first. */
function laeufe(white, n) {
  const runs = []
  for (const down of [false, true]) for (let line = 0; line < n; line++) {
    let run = []
    for (let i = 0; i <= n; i++) {
      const cell = down ? i * n + line : line * n + i
      if (i < n && white[cell]) run.push(cell)
      else {
        if (run.length) runs.push({ down, cells: run })
        run = []
      }
    }
  }
  return runs
}

/** Puts one word at a random place. Returns {fest: cell > letter, schwarz: cells before and after it}. */
function legen(word, n) {
  const down = Math.random() < 0.5
  const line = Math.floor(Math.random() * n), from = Math.floor(Math.random() * (n - word.length + 1))
  const at = (i) => (down ? i * n + line : line * n + i)
  const ends = [from - 1, from + word.length].filter((i) => i >= 0 && i < n)
  return { fest: new Map([...word].map((c, i) => [at(from + i), c])), schwarz: new Set(ends.map(at)) }
}

function zusammenhaengend(white, n) {
  const left = new Set(white.flatMap((x, i) => (x ? [i] : [])))
  const stack = [left.values().next().value]
  left.delete(stack[0])
  while (stack.length) {
    const c = stack.pop()
    for (const d of [c % n ? c - 1 : -1, (c + 1) % n ? c + 1 : -1, c - n, c + n]) if (left.delete(d)) stack.push(d)
  }
  return !left.size
}

/** Simulated annealing: a pattern with exactly `target` words, few runs of two or three letters, no stairs of black cells and as many 2x2 blocks as possible, or null. */
function muster(n, target, { fest, schwarz }) {
  const dicht = target > 80 ? 0 : target > GROSS ? 0.25 : 0.5 // the larger the grid, the fewer crossings it can fill
  const open = [...Array(n * n).keys()].filter((c) => !fest.has(c) && !schwarz.has(c))
  const white = Array.from({ length: n * n }, (_, c) => (fest.has(c) ? true : schwarz.has(c) ? false : Math.random() < 0.75))
  const rate = () => {
    const single = new Uint8Array(n * n)
    let bad = 0, words = 0, kurz = 0, drei = 0
    for (const { cells } of laeufe(white, n)) {
      if (cells.length === 1) bad += single[cells[0]]++ ? 1 : 0 // a letter in no word at all
      else words++
      if (cells.length === 2) kurz++
      if (cells.length === 3) drei++
      if (cells.length > MAX_FUELL - 1 && !cells.every((c) => fest.has(c))) bad += cells.length - MAX_FUELL + 1
    }
    let blocks = 0
    for (let c = 0; c < n * (n - 1); c++) if ((c + 1) % n && white[c] && white[c + 1] && white[c + n] && white[c + n + 1]) blocks++
    bad += Math.abs(words - target) + Math.max(0, kurz - target * ZWEI_ANTEIL)
    // Black cells corner to corner form stairs: without a penalty they run diagonally through the whole grid.
    let treppen = 0, schief = 0
    const schwarzAn = (r, c) => r >= 0 && c >= 0 && r < n && c < n && !white[r * n + c]
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
      if (white[r * n + c]) continue
      for (const d of [1, -1]) {
        if (!schwarzAn(r + 1, c + d)) continue
        schief += d
        if (schwarzAn(r + 2, c + 2 * d)) treppen++
      }
    }
    return { bad, cost: bad * 3 + Math.max(0, drei - target * DREI_ANTEIL) * 2 - blocks * dicht + treppen * 2 + Math.abs(schief) * 0.3 }
  }
  let now = rate()
  const steps = n * n * 45
  for (let s = 0; s < steps; s++) {
    const cell = open[Math.floor(Math.random() * open.length)]
    white[cell] = !white[cell]
    const next = rate()
    const heat = 2.5 * (1 - s / steps) + 0.05
    if (next.cost <= now.cost || Math.random() < Math.exp((now.cost - next.cost) / heat)) now = next
    else white[cell] = !white[cell]
    if (s > steps * 0.8 && !now.bad && zusammenhaengend(white, n)) return white
  }
  return null
}

const WORTE_PRO_INT = 32

/** Per word length: the words and, for each position and letter, a bit set of the words that have it there. */
function verzeichnis(words) {
  const index = new Map()
  for (const length of new Set(words.map((x) => x.length))) {
    const list = words.filter((x) => x.length === length)
    const size = Math.ceil(list.length / WORTE_PRO_INT)
    const masks = Array.from({ length }, () => Array.from(ABC, () => new Uint32Array(size)))
    list.forEach((word, k) => [...word].forEach((c, p) => (masks[p][ABC.indexOf(c)][k >> 5] |= 1 << (k & 31))))
    const all = new Uint32Array(size)
    list.forEach((_, k) => (all[k >> 5] |= 1 << (k & 31)))
    index.set(length, { list, masks, all })
  }
  return index
}

/** Fills the pattern with words, none twice, starting with up to `most` theme words. Returns the letter of each cell, or null.
 *  `streit` counts the dead ends per slot, also over several calls: slots that often fail are filled first. */
function fuellen(white, n, fest, index, thema, most, deadline, streit) {
  const slots = laeufe(white, n).filter((r) => r.cells.length > 1)
  if (slots.some((s) => !index.has(s.cells.length))) return null
  const data = slots.map((s) => index.get(s.cells.length))
  const cross = Array.from({ length: n * n }, () => [])
  slots.forEach((s, k) => s.cells.forEach((c, p) => cross[c].push([k, p])))

  /** Narrows letters per cell and words per slot against each other until nothing changes; false = dead end. */
  const narrow = (state, queue) => {
    const waiting = new Set(queue)
    for (const k of waiting) {
      waiting.delete(k)
      const { masks } = data[k]
      const dom = state.doms[k]
      for (let p = 0; p < slots[k].cells.length; p++) {
        const cell = slots[k].cells[p]
        const before = state.letters[cell]
        let after = 0
        for (let l = 0; l < ABC.length; l++) {
          if (!(before & (1 << l))) continue
          const mask = masks[p][l]
          for (let i = 0; i < dom.length; i++) if (dom[i] & mask[i]) { after |= 1 << l; break }
        }
        if (!after) {
          streit.set(k, (streit.get(k) ?? 1) + 1)
          return false
        }
        if (after === before) continue
        state.letters[cell] = after
        for (const [other, q] of cross[cell]) {
          if (other === k) continue
          const old = state.doms[other]
          const next = new Uint32Array(old.length)
          for (let l = 0; l < ABC.length; l++) if (after & (1 << l)) data[other].masks[q][l].forEach((x, i) => (next[i] |= x & old[i]))
          state.doms[other] = next
          waiting.add(other)
        }
      }
    }
    return true
  }
  const wordsOf = (dom, list) => {
    const words = []
    dom.forEach((bits, i) => { for (; bits; bits &= bits - 1) words.push((i << 5) + 31 - Math.clz32(bits & -bits)) })
    return words.map((k) => ({ k, word: list[k] }))
  }
  const count = (dom) => dom.reduce((sum, x) => { for (; x; x &= x - 1) sum++; return sum }, 0)

  /** The state with word number `k` in the slot, or null if that is a dead end. */
  const put = (state, slot, k) => {
    const one = new Uint32Array(state.doms[slot].length)
    one[k >> 5] = 1 << (k & 31)
    const doms = state.doms.map((dom, s) => {
      if (s === slot) return one
      if (data[s] !== data[slot] || !(dom[k >> 5] & one[k >> 5])) return dom
      const without = dom.slice()
      without[k >> 5] &= ~one[k >> 5]
      return without
    })
    const next = { doms, letters: state.letters.slice() }
    return narrow(next, [slot]) ? next : null
  }

  const search = (state, todo) => {
    if (!todo.length) return state.letters
    if (Date.now() > deadline) return null
    const sizes = new Map(todo.map((k) => [k, count(state.doms[k]) / (streit.get(k) ?? 1)]))
    const slot = todo.reduce((a, b) => (sizes.get(b) < sizes.get(a) ? b : a))
    const words = shuffle(wordsOf(state.doms[slot], data[slot].list))
    const tries = [...words.filter((x) => thema.has(x.word)), ...words.filter((x) => !thema.has(x.word))].slice(0, 40)
    for (const { k } of tries) {
      const next = put(state, slot, k)
      const done = next && search(next, todo.filter((s) => s !== slot))
      if (done) return done
      if (Date.now() > deadline) return null
    }
    return null
  }

  const start = { doms: data.map((d) => d.all), letters: new Int32Array(n * n).fill((1 << ABC.length) - 1) }
  for (const [cell, letter] of fest) {
    start.letters[cell] = 1 << ABC.indexOf(letter)
    for (const [k, p] of cross[cell]) start.doms[k] = start.doms[k].map((x, i) => x & data[k].masks[p][ABC.indexOf(letter)][i])
  }
  if (!narrow(start, slots.keys())) return null
  let state = start
  const todo = new Set(slots.keys())
  for (const word of shuffle([...thema])) {
    if (slots.length - todo.size >= most) break
    for (const slot of shuffle([...todo].filter((s) => slots[s].cells.length === word.length))) {
      const k = data[slot].list.indexOf(word)
      const next = k >= 0 && state.doms[slot][k >> 5] & (1 << (k & 31)) ? put(state, slot, k) : null
      if (!next) continue
      state = next
      todo.delete(slot)
      break
    }
  }
  const letters = search(state, [...todo])
  return letters ? Array.from(letters, (x, c) => (white[c] ? ABC[Math.log2(x)] : null)) : null
}

/** Grid without empty edges, numbers and word lists. */
function ausgabe(letters, n, thema) {
  const used = letters.flatMap((x, c) => (x ? [c] : []))
  const ys = used.map((c) => Math.floor(c / n)), xs = used.map((c) => c % n)
  const [top, left] = [Math.min(...ys), Math.min(...xs)]
  const rows = Math.max(...ys) - top + 1, cols = Math.max(...xs) - left + 1
  const runs = laeufe(letters.map(Boolean), n).filter((r) => r.cells.length > 1)
  const starts = [...new Set(runs.map((r) => r.cells[0]))].sort((a, b) => a - b)
  const num = new Map(starts.map((c, i) => [c, i + 1]))
  const cut = (value) => Array.from({ length: rows }, (_, r) => Array.from({ length: cols }, (_, c) => value((r + top) * n + c + left)))
  const list = (down) => runs.filter((r) => r.down === down).map((r) => {
    const word = r.cells.map((c) => letters[c]).join("")
    return { num: num.get(r.cells[0]), word, thema: thema.has(word) }
  }).sort((a, b) => a.num - b.num)
  return { rows, cols, grid: cut((c) => letters[c]), nums: cut((c) => num.get(c) ?? 0), across: list(false), down: list(true) }
}

/** Crossword with exactly `anzahl` words, as many as possible from `themenwoerter`: with a theme it uses `suche`
 *  seconds to find the best one. `stufe` (leicht, mittel, schwer) picks the filler words, not the theme words.
 *  Returns {grid, nums, across, down, rows, cols}, or null after `seconds`. */
export function kreuzwort(anzahl = 40, themenwoerter = [], { stufe = "mittel", suche = 6, seconds = anzahl > 100 ? 40 : 20 } = {}) {
  const n = Math.max(5, Math.round(Math.sqrt(anzahl * felderProWort(anzahl))))
  const thema = new Set(themenwoerter.filter((x) => x.length <= n && !gesperrt(x)))
  const lange = [...thema].filter((x) => x.length >= MAX_FUELL)
  const kurz = stufe === "leicht" ? DREI_LEICHT : DREI
  const grund = [...ZWEI, ...kurz, ...LANGE.filter((e) => e.w.length <= MAX_FUELL && STUFEN[stufe](e)).map((e) => e.w)].filter((x) => !gesperrt(x))
  const index = verzeichnis([...new Set([...grund, ...thema])])
  const fuellZeit = Math.max(150, anzahl * 1.7) // ms per filling
  const start = Date.now()
  let best = null, most = -1
  while (Date.now() < start + (best ? suche : seconds) * 1000) {
    const { fest, schwarz } = lange.length && Math.random() < 0.5 ? legen(shuffle(lange)[0], n) : { fest: new Map(), schwarz: new Set() }
    const white = muster(n, anzahl, { fest, schwarz })
    // Several fillings per pattern: a pattern costs more than a try. A filling works quickly or hardly ever.
    const streit = new Map()
    for (let t = 0; white && t < (thema.size ? 12 : 6); t++) {
      const ziel = thema.size ? Math.max(1, most + 1 + (t % 3)) : 0
      const letters = fuellen(white, n, fest, index, thema, ziel, Date.now() + fuellZeit, streit)
      if (!letters) continue
      const found = ausgabe(letters, n, thema)
      if (!thema.size) return found
      const hits = [...found.across, ...found.down].filter((e) => e.thema).length
      if (hits > most) [best, most] = [found, hits]
    }
  }
  return best
}
