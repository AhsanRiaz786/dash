// Collects the licence of every package that ends up in the site into public/licences.txt.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'

const root = join(import.meta.dirname, '..'), seen = new Map(), missing = []
const read = path => JSON.parse(readFileSync(path, 'utf8'))

function find(name, from) {
  for (let at = from; ; at = dirname(at)) {
    const folder = join(at, 'node_modules', name)
    if (existsSync(join(folder, 'package.json'))) return folder
    if (at === dirname(at)) return
  }
}

function visit(name, from) {
  const folder = find(name, from)
  if (!folder || seen.has(folder)) return
  const about = read(join(folder, 'package.json'))
  const file = readdirSync(folder).find(entry => /^(licen[sc]e|copying|ofl)/i.test(entry))
  seen.set(folder, { title: `${about.name} ${about.version}`, licence: typeof about.license === 'string' ? about.license : 'see below', text: file ? readFileSync(join(folder, file), 'utf8').replaceAll('\r', '').trim() : '' })
  if (!file) missing.push(about.name)
  for (const next of Object.keys(about.dependencies ?? {})) visit(next, folder)
}

Object.keys(read(join(root, 'package.json')).dependencies).forEach(name => visit(name, root))
// Packages with the same words share one entry.
const groups = new Map()
for (const { title, licence, text } of seen.values()) {
  const key = text || `Licence: ${licence}`
  groups.set(key, [...(groups.get(key) ?? []), `${title} (${licence})`])
}
const assets = join(root, '..', 'dash_app', 'assets'), words = (...at) => readFileSync(join(assets, ...at), 'utf8').replaceAll('\r', '').trim()
const own = readFileSync(join(root, '..', 'LICENSE'), 'utf8').replaceAll('\r', '').trim()
const parts = [['Dash', own], ['Phosphor Icons and Lobe Icons (MIT)', words('ICONS-LICENSE.txt')], ['Clash Display and General Sans by Indian Type Foundry', 'ITF Free Font License: https://www.fontshare.com/licenses/itf-ffl'], ...[...groups].map(([text, names]) => [names.sort().join('\n'), text])]
mkdirSync(join(root, 'public'), { recursive: true })
writeFileSync(join(root, 'public', 'licences.txt'), `This site is built with the work of others. Thank you.\n\n${parts.map(([names, text]) => `${'='.repeat(72)}\n${names}\n${'='.repeat(72)}\n\n${text}\n`).join('\n')}`)
console.log(`${seen.size} packages, ${groups.size} licence texts${missing.length ? `, without a file: ${missing.join(', ')}` : ''}`)
