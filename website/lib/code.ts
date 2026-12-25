import { readFileSync } from 'node:fs'
import { join } from 'node:path'

export type Excerpt = { file: string; start: number; lines: string[] }

/** Real lines of the app, read when the site is built. The build stops if the marked line is gone. */
export function excerpt(file: string, from: string, count: number): Excerpt {
  const lines = readFileSync(join(process.cwd(), '..', file), 'utf8').split(/\r?\n/), at = lines.findIndex(line => line.includes(from))
  if (at < 0) throw new Error(`“${from}” is no longer in ${file}`)
  const part = lines.slice(at, at + count), edge = Math.min(...part.filter(Boolean).map(line => line.search(/\S/)))
  return { file, start: at + 1, lines: part.map(line => line.slice(edge)) }
}
