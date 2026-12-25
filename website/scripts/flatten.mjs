// A build on Windows writes `__next.setup/__PAGE__.txt`, but the site asks for `__next.setup.__PAGE__.txt`.
// Without the right names a page is not fetched ahead. On other systems there is nothing to do.
import { readdirSync, renameSync, rmSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'

const files = folder => readdirSync(folder).flatMap(name => (statSync(join(folder, name)).isDirectory() ? files(join(folder, name)) : [join(folder, name)]))
let count = 0
function walk(folder) {
  for (const name of readdirSync(folder)) {
    const path = join(folder, name)
    if (!statSync(path).isDirectory()) continue
    if (!name.startsWith('__next.')) { walk(path); continue }
    for (const file of files(path)) { renameSync(file, join(folder, relative(folder, file).split(sep).join('.'))); count++ }
    rmSync(path, { recursive: true })
  }
}
walk(join(import.meta.dirname, '..', 'out'))
if (count) console.log(`${count} files renamed`)
