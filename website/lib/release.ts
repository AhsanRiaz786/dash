// The one place that knows what can be downloaded. Until `published` is true, no page links to a file.
export type Platform = 'windows' | 'mac-arm' | 'mac-intel'
export const RELEASE = {
  version: '1.0.0',
  published: false,
  files: {
    windows: { title: 'Windows', needs: 'Windows 10 or 11, 64-bit', file: 'Dash-1.0.0-windows-x64-setup.exe', size: '77 MB', state: 'Built and tested on Windows 11' },
    'mac-arm': { title: 'Mac with Apple silicon', needs: 'macOS 13 or newer', file: 'Dash-1.0.0-macos-arm64.dmg', size: '', state: 'Written, not yet tried on a real Mac' },
    'mac-intel': { title: 'Mac with Intel', needs: 'macOS 13 or newer', file: 'Dash-1.0.0-macos-x86_64.dmg', size: '', state: 'Written, not yet tried on a real Mac' },
  },
} as const
export const fileUrl = (platform: Platform) =>
  `https://github.com/m-faizananwar/dash/releases/download/v${RELEASE.version}/${RELEASE.files[platform].file}`
