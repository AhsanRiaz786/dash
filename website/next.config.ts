import type { NextConfig } from 'next'

const config: NextConfig = {
  output: 'export',
  trailingSlash: true, // so a plain file host can serve /setup/ from setup/index.html
  images: { unoptimized: true }, // pictures are sized and compressed before they are added
  devIndicators: false,
  agentRules: false, // the dev server writes no files of its own into the project
}

export default config
