import installer from './installer.json'
import mac from './mac.json'

// The one place that knows what can be downloaded.
// Set NEXT_PUBLIC_RELEASED=yes once the code and the file are public. Until then the site says so, and links to neither.
// The name, the size and the checksum come from installer.json, which packaging/build.py writes for every installer.
export const OUT = process.env.NEXT_PUBLIC_RELEASED === 'yes'
if (OUT && !/^[0-9a-f]{64}$/.test(installer.sha256)) throw new Error('The installer has no checksum yet. Build it first.')
export const RELEASE = { ...installer, size: `${Math.round(installer.bytes / 1e6)} MB`, needs: 'Windows 10 or 11, 64-bit' }
const at = (version: string, file: string) => `https://github.com/m-faizananwar/dash/releases/download/v${version}/${file}`
export const FILE = at(RELEASE.version, RELEASE.file)
// The Mac app comes in two files, one for each kind of processor. Without them no page offers a Mac version.
export const MACS = (OUT ? mac.files as { chip: string; about: string; file: string; bytes: number; sha256: string }[] : []).map(one => ({ ...one, size: `${Math.round(one.bytes / 1e6)} MB`, href: at(mac.version, one.file) }))
export const MAC = MACS.length > 0
export const SYSTEMS = MAC ? 'Windows and Mac' : 'Windows 10 and 11'
