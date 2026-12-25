import type { NextConfig } from 'next'

// Shared links, the site map and robots.txt carry the real address, so a build for the web needs it.
if (process.env.npm_lifecycle_event === 'build' && !process.env.NEXT_PUBLIC_SITE_URL)
  throw new Error('Set NEXT_PUBLIC_SITE_URL to the address the site will have, such as https://dash.example. To look at a build on this computer, use: npm run build:local')

const config: NextConfig = {
  output: 'export',
  trailingSlash: true, // so a plain file host can serve /setup/ from setup/index.html
  images: { unoptimized: true }, // pictures are sized and compressed before they are added
  devIndicators: false,
  agentRules: false, // the dev server writes no files of its own into the project
}

export default config
