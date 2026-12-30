// Gets the two fonts of this site before a build. Their licence allows them on a website, not in a public repository.
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const folder = join(import.meta.dirname, '..', 'app', 'fonts'), from = 'https://cdn.fontshare.com/wf/'
const FONTS = [
  ['clash-display.woff2', 'DK2FOA46SRWJ5HXWWU5TK4N4CMHYD236/FPEAXZZSH5L2K5MTJFRIWD2MC32IJMN3/THOOS4VOCKT7H2XEB27NQDYM2NYS4AAR.woff2', 'e0ec5644c93b04de82f06a076beabfd0e3688ff89655affecf17c92e2747a45d'],
  ['general-sans.woff2', 'LHQJ5KSAL7VGAEIDSTEXCCOIUKFLT2I6/GW57XUEG4ZBVMLZZTQZTGYPROITRRQ5W/JA3IZUEMJ2J6WWT2OQVJOAWDXO3YL4YG.woff2', '49d3fbd2f1bcc9850d8d939cabf107d6ade508ce08419fca466b06879e4a0a8e'],
]
const sum = file => createHash('sha256').update(file).digest('hex')
for (const [name, path, known] of FONTS) {
  const place = join(folder, name)
  if (existsSync(place) && sum(readFileSync(place)) === known) continue
  const answer = await fetch(from + path)
  const file = Buffer.from(await answer.arrayBuffer())
  if (!answer.ok || sum(file) !== known) throw new Error(`${name} did not arrive as expected.`)
  writeFileSync(place, file)
  console.log(`${name} fetched`)
}
