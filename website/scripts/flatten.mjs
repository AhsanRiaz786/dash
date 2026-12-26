// A build on Windows writes `__next.setup/__PAGE__.txt`, but the site asks for `__next.setup.__PAGE__.txt`.
// Without the right names a page is not fetched ahead. On other systems there is nothing to do.
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs'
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
const out = join(import.meta.dirname, '..', 'out')
walk(out)
if (count) console.log(`${count} files renamed`)

// Plain file hosts often refuse anything over 25 MB, so a film that is too large is noticed here.
const large = files(out).filter(file => statSync(file).size > 25_000_000)
if (large.length) { console.error(`Over 25 MB: ${large.map(file => relative(out, file)).join(', ')}`); process.exit(1) }

// Every page allows the scripts that were built into it and no others, so words that got onto a page can never run.
// The rule stands in the page itself, because each page has scripts of its own. The host adds the rest from _headers.
for (const file of files(out).filter(name => name.endsWith('.html'))) {
  const page = readFileSync(file, 'utf8')
  const sums = new Set([...page.matchAll(/<script(?![^>]*\bsrc=)(?![^>]*json)[^>]*>([\s\S]*?)<\/script>/g)].map(([, code]) => `'sha256-${createHash('sha256').update(code).digest('base64')}'`))
  const rule = `<meta http-equiv="Content-Security-Policy" content="script-src 'self' ${[...sums].join(' ')}; object-src 'none'; base-uri 'self'"/>`
  if (!/<meta charSet="utf-8"\/>/i.test(page)) { console.error(`No place for the script rule in ${relative(out, file)}`); process.exit(1) }
  writeFileSync(file, page.replace(/<meta charSet="utf-8"\/>/i, first => first + rule))
}
