// The one place that knows what can be downloaded.
// Set NEXT_PUBLIC_RELEASED=yes once the code and the files are public. Until then the site says so, and links to neither.
export const OUT = process.env.NEXT_PUBLIC_RELEASED === 'yes'
export type Platform = 'windows' | 'mac-arm' | 'mac-intel'
type File = { title: string; needs: string; file: string; size: string; state: string; ready: boolean }
export const RELEASE = {
  version: '1.0.0',
  files: {
    windows: { title: 'Windows', needs: 'Windows 10 or 11, 64-bit', file: 'Dash-1.0.0-windows-x64-setup.exe', size: '77 MB', state: 'Built, and tested on Windows 11', ready: true },
    'mac-arm': { title: 'Mac with Apple silicon', needs: 'macOS 13 or newer', file: 'Dash-1.0.0-macos-arm64.dmg', size: '', state: 'Waiting for a test on a real Mac', ready: false },
    'mac-intel': { title: 'Mac with Intel', needs: 'macOS 13 or newer', file: 'Dash-1.0.0-macos-x86_64.dmg', size: '', state: 'Waiting for a test on a real Mac', ready: false },
  } satisfies Record<Platform, File>,
}
export const fileUrl = (platform: Platform) =>
  `https://github.com/m-faizananwar/dash/releases/download/v${RELEASE.version}/${RELEASE.files[platform].file}`
