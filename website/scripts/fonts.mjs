// Gets the two fonts of this site before a build. Their licence allows them on a website, not in a public repository.
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const folder = join(import.meta.dirname, '..', 'app', 'fonts'), from = 'https://cdn.fontshare.com/wf/'
const FONTS = [
  ['chillax.woff2', 'ZYDQ23QUC5RIWZP2XNQDB6EQIKJAJRWI/OQWULF7QT4HTMBH6W3XY6DESOSZLWT3L/7L7IIHAKMJC3Z2MTNHMMKSRMMTKZN4OJ.woff2', '4554fa2df4959226daea1f25a22cd54a7e5d2539e59769d0071547713d416106'],
  ['supreme.woff2', 'DLQ4UJISF7NR5UWCRH7SSBZSGVFYEQVB/ECAFP4IWEYQWGLRGLDAA4D47EQQC2YFW/WC57ME7FJIJNRKIFOCKR52F2X2KO67EO.woff2', 'cc6fdb521873b0349da24fb8e00fdf3d15701c3c953b5f862643fe2fa1c498bb'],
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
