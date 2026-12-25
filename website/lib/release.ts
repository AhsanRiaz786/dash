// The one place that knows what can be downloaded.
// Set NEXT_PUBLIC_RELEASED=yes once the code and the file are public. Until then the site says so, and links to neither.
export const OUT = process.env.NEXT_PUBLIC_RELEASED === 'yes'
export const RELEASE = { version: '1.0.0', file: 'Dash-1.0.0-windows-x64-setup.exe', size: '77 MB', needs: 'Windows 10 or 11, 64-bit' }
export const FILE = `https://github.com/m-faizananwar/dash/releases/download/v${RELEASE.version}/${RELEASE.file}`
