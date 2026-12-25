import '@fontsource-variable/geist-mono'
import '@fontsource-variable/host-grotesk'
import '@fontsource-variable/inter-tight'
import type { Metadata, Viewport } from 'next'
import type { ReactNode } from 'react'
import { PointerLight, THEME } from '@/components/Client'
import { Footer } from '@/components/Footer'
import { Nav } from '@/components/Nav'
import { Notes } from '@/components/ui/Over'
import { SITE } from '@/lib/site'
import './globals.css'

const line = 'Dash is a free desktop app that listens to your computer, spots the question and shows an answer built on your own notes. For practice, study and meetings where help is allowed.'
export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: { default: 'Dash: hear the question, see the answer', template: '%s | Dash' },
  description: line,
  openGraph: { siteName: 'Dash', type: 'website', title: 'Hear the question. See the answer.', description: line, images: [{ url: '/share.png', width: 1200, height: 630 }] },
  twitter: { card: 'summary_large_image' },
}
export const viewport: Viewport = { themeColor: [{ media: '(prefers-color-scheme: light)', color: '#f3f3f4' }, { media: '(prefers-color-scheme: dark)', color: '#131010' }] }

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: THEME }} /></head>
      <body>
        <Nav />
        <main id="main" tabIndex={-1} className="outline-none">{children}</main>
        <Footer />
        <Notes />
        <PointerLight />
      </body>
    </html>
  )
}
