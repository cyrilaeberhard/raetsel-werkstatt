// One per processor core: searches on its own and reports its hardest Sudoku.
import { sudokuUltra } from "./werkstatt.js"

onmessage = async ({ data: ms }) => postMessage(await sudokuUltra(ms))
