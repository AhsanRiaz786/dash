import installer from './installer.json'

// The one place that knows what can be downloaded.
// Set NEXT_PUBLIC_RELEASED=yes once the code and the file are public. Until then the site says so, and links to neither.
// The name, the size and the checksum come from installer.json, which packaging/build.py writes for every installer.
export const OUT = process.env.NEXT_PUBLIC_RELEASED === 'yes'
if (OUT && !/^[0-9a-f]{64}$/.test(installer.sha256)) throw new Error('The installer has no checksum yet. Build it first.')
export const RELEASE = { ...installer, size: `${Math.round(installer.bytes / 1e6)} MB`, needs: 'Windows 10 or 11, 64-bit' }
export const FILE = `https://github.com/m-faizananwar/dash/releases/download/v${RELEASE.version}/${RELEASE.file}`
