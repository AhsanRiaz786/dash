// Looks at the finished site the way a visitor's browser and an attacker would.
//   node scripts/check.mjs [folder] [--released]     "out" unless another folder is given
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'

const released = process.argv.includes('--released'), here = join(import.meta.dirname, '..')
const out = process.argv.slice(2).find(one => !one.startsWith('--')) ?? join(here, 'out')
const files = folder => readdirSync(folder).flatMap(name => (statSync(join(folder, name)).isDirectory() ? files(join(folder, name)) : [join(folder, name)]))
const all = files(out), read = file => readFileSync(file, 'utf8'), name = file => relative(out, file).replaceAll('\\', '/')
const pages = all.filter(file => file.endsWith('.html')), written = all.filter(file => /\.(html|js|css|txt|json|xml|webmanifest)$/.test(file) || file.endsWith('_headers'))
const wrong = [], must = (right, words) => { if (!right) wrong.push(words) }

// What the host has to send with every page.
const headers = existsSync(join(out, '_headers')) ? read(join(out, '_headers')) : ''
for (const line of ['X-Content-Type-Options: nosniff', 'X-Frame-Options: DENY', 'Referrer-Policy: strict-origin-when-cross-origin', 'Strict-Transport-Security: max-age=', "default-src 'self'", "connect-src 'self'", "object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'", 'Permissions-Policy: camera=(), microphone=()'])
  must(headers.includes(line), `_headers lacks ${line}`)
// The film: it starts before all of it is here, it has its words, and without it nothing on the page promises one.
const first = read(join(out, 'index.html')), film = join(out, 'media/product-film.mp4')
// One stranger may come in, and only on a site that asks its visitors about it: the count of visits.
const HOSTS = ' https://*.clarity.ms https://c.bing.com', asks = / data-visits="\w+"/.test(first)
must(!/unsafe-eval|\*\.|https?:/.test(headers.replaceAll(HOSTS, '')), '_headers allows too much')
must(asks === headers.includes(HOSTS), asks ? '_headers does not let in the count of visits' : '_headers lets in a host that no page needs')

if (first.includes('id="film"')) {
  const bytes = existsSync(film) ? readFileSync(film) : Buffer.alloc(0)
  must(bytes.length > 0, 'The film is on the page, but its file is missing')
  must(bytes.length < 25e6, 'The film is larger than 25 MB')
  must(bytes.indexOf('moov') > 0 && bytes.indexOf('moov') < bytes.indexOf('mdat'), 'The film starts only after all of it is loaded: save it with its index at the front')
  must(existsSync(join(out, 'media/product-film.vtt')), 'The film has no captions')
  for (const loop of ['um', 'practice', 'friday']) for (const kind of ['mp4', 'jpg']) must(existsSync(join(out, `media/loop-${loop}.${kind}`)), `The scene lacks loop-${loop}.${kind}`)
} else must(!first.includes('Watch with sound'), 'The first page promises a film that is not there')

// Nothing secret, and no way to a database.
const SECRET = /gsk_\w{20}|AIza[\w-]{30}|\bsk-[\w-]{20}|gh[pousr]_\w{30}|github_pat_|AKIA[0-9A-Z]{16}|xox[baprs]-|-----BEGIN|eyJ[\w-]{16,}\.eyJ/
const STORE = /(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|rediss?|libsql):\/\/|supabase\.co|firebaseio\.com|neon\.tech|upstash\.io|DATABASE_URL/i
for (const file of written) {
  const text = read(file)
  must(!SECRET.test(text), `${name(file)} holds something that looks like a key: ${text.match(SECRET)?.[0].slice(0, 12)}`)
  must(!STORE.test(text), `${name(file)} names a database: ${text.match(STORE)?.[0]}`)
}
must(!all.some(file => /\.(map|env|pem|key)$|\.env/.test(file)), 'A file is there that should not be published')

// The site names itself in shared links and in its map. That has to be one public address, or the build is only for this computer.
const own = new Set(written.filter(file => /\.(?:html|xml|txt)$/.test(file)).flatMap(file => [...read(file).matchAll(/(?:rel="canonical" href="|property="og:(?:url|image)" content="|<loc>|^Sitemap: )(\w+:\/\/[^/"<\s]+)/gim)].map(([, at]) => at.toLowerCase())))
const open = at => /^https:\/\/(?!.*\.(?:local|lan|home|internal|localhost|test|example)$)(?:[a-z0-9-]+\.)+[a-z][a-z0-9-]*$/.test(at)
const here_only = [...own].some(at => /^http:\/\/localhost:\d+$/.test(at)) && own.size === 1
must(own.size === 1, `The site names itself in ${own.size} ways: ${[...own].join(', ')}`)
must(here_only ? !released : [...own].every(open), `${[...own][0]} is not an address for everybody: build with NEXT_PUBLIC_SITE_URL`)
if (!here_only) for (const file of written) if (!file.endsWith('.js')) must(!/\/\/(?:localhost|127\.|0\.0\.0\.0|\[::1\])/i.test(read(file)), `${name(file)} names this computer`)

// Only its own scripts run, and nothing is loaded from elsewhere.
const site = new Map(pages.map(file => [`/${name(file).replace(/(^|\/)index\.html$/, '$1')}`, read(file)]))
for (const [path, page] of site) {
  const rule = page.match(/http-equiv="Content-Security-Policy" content="([^"]*)"/)?.[1] ?? ''
  must(rule && !rule.includes('unsafe-inline'), `${path} has no rule for its scripts`)
  must(page.indexOf('http-equiv="Content-Security-Policy"') < page.indexOf('<script'), `${path} has a script before its rule`)
  for (const [, code] of page.matchAll(/<script(?![^>]*\bsrc=)(?![^>]*json)[^>]*>([\s\S]*?)<\/script>/g)) must(rule.includes(createHash('sha256').update(code).digest('base64')), `${path} has a script that its rule does not know`)
  const marks = page.replace(/<script[\s\S]*?<\/script>/g, '')
  must(!/<[a-z][^>]*\son\w+="/i.test(marks), `${path} has code in an attribute`)
  for (const [tag] of page.matchAll(/<(?:script|img|source|video|audio|iframe|link)\b[^>]*>/g)) if (!/rel="(?:canonical|alternate)"/.test(tag)) must(!/(?:src|href|srcset)="(?:https?:)?\/\//i.test(tag), `${path} loads from elsewhere: ${tag.slice(0, 120)}`)
  for (const [tag] of marks.matchAll(/<a\b[^>]*target="_blank"[^>]*>/g)) must(/rel="[^"]*(?:noreferrer|noopener)/.test(tag), `${path} opens a page that could take over this one: ${tag.slice(0, 120)}`)
  // Every link leads somewhere.
  for (const [, to] of marks.matchAll(/<a\b[^>]*\shref="([^"]*)"/g)) {
    must(!/^(?:javascript|data):/i.test(to) && to !== '' && to !== '#', `${path} has a link to nothing: ${to}`)
    must(!/\/\/localhost|127\.0\.0\.1/.test(to), `${path} links to this computer: ${to}`)
    if (!/^[/#]/.test(to) || to.startsWith('//')) continue
    const [where, part] = to.split('#'), target = where || path
    if (!site.has(target)) { must(existsSync(join(out, target)), `${path} links to ${to}, which is not there`); continue }
    if (part) must(new RegExp(`\\sid="${part}"`).test(site.get(target)), `${path} links to ${to}, but nothing there has that name`)
  }
}

// Before the release the site says so and offers nothing. After it, the real file, its size and its checksum.
const facts = JSON.parse(readFileSync(join(here, 'lib/installer.json'), 'utf8')), get = site.get('/download/') ?? '', everything = [...site.values()].join('\n')
const size = `${Math.round(facts.bytes / 1e6)} MB`, address = `/releases/download/v${facts.version}/${facts.file}`
if (released) {
  must(/^[0-9a-f]{64}$/.test(facts.sha256), 'The installer has no checksum')
  must(new RegExp(`<a[^>]*href="https://github\\.com/[^"]*${address.replaceAll('.', '\\.')}"[^>]*>`).test(get), 'The download button does not lead to the file')
  must(get.includes('Download for Windows') && get.includes(size) && get.includes(facts.file) && get.includes(facts.sha256), 'The download page lacks the name, the size or the checksum')
  const macs = JSON.parse(readFileSync(join(here, 'lib/mac.json'), 'utf8'))
  for (const one of macs.files) must(get.includes(`/releases/download/v${macs.version}/${one.file}`) && get.includes(one.sha256) && /^[0-9a-f]{64}$/.test(one.sha256), `The download page lacks ${one.file} or its checksum`)
  must(!/not out yet/i.test(everything.replace(/<script[\s\S]*?<\/script>/g, '')), 'A page still says that the app is not out')
} else {
  must(/not out yet/i.test(get), 'The download page does not say that the app is not out')
  must(!everything.includes('/releases/download/'), 'A page offers a file that nobody can fetch')
}

if (wrong.length) { console.error([...new Set(wrong)].map(one => `- ${one}`).join('\n')); process.exit(1) }
console.log(`${pages.length} pages and ${all.length} files are as they should be, ${released ? 'released' : 'before the release'}${here_only ? '. Built for a look on this computer, not for publishing' : ''}`)
