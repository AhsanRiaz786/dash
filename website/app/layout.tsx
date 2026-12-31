import '@fontsource-variable/geist-mono'
import '@fontsource-variable/host-grotesk'
import type { Metadata, Viewport } from 'next'
import type { ReactNode } from 'react'
import { PageChange, PointerLight, Sounds } from '@/components/Client'
import { Visits } from '@/components/Visits'
import { CLARITY } from '@/lib/visits'
import { Feedback } from '@/components/Feedback'
import { Footer } from '@/components/Footer'
import { Nav } from '@/components/Nav'
import { Notes } from '@/components/ui/Over'
import { SITE } from '@/lib/site'
import { FIRST } from '@/lib/theme'
import './globals.css'
import './icons.css'
import './film.css'
import './quiet.css'
import './minutes.css'
import './motion.css'
import './story.css'
import './reel.css'
import './when.css'
import './fold.css'
import './ask.css'
import './opening.css'
import './glass.css'

const line = 'Dash is a free meeting assistant for Windows and Mac. Someone asks a question in your call, and Dash shows a short answer from your notes in a small window at the side.'
export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: { default: 'Dash: dashing with you, even in hard times', template: '%s | Dash' },
  description: line,
  openGraph: { siteName: 'Dash', type: 'website', title: 'Dashing with you, even in hard times.', description: line, images: [{ url: '/share.png', width: 1200, height: 630 }] },
  twitter: { card: 'summary_large_image' },
}
export const viewport: Viewport = { themeColor: [{ media: '(prefers-color-scheme: light)', color: '#f3f3f4' }, { media: '(prefers-color-scheme: dark)', color: '#131010' }] }

/** Without scripts nothing folds away or waits for its turn, and what can't work is not offered. */
const PLAIN = '[data-fold]{display:grid!important;grid-template-rows:1fr!important;opacity:1!important}[data-word]{opacity:1!important;transform:none!important}.tale{height:auto!important}.tale>div{position:static!important;height:auto!important;padding-bottom:96px}.tale li{grid-area:auto!important;opacity:1!important}#evidence,#step-picture,[data-tale],#opening,.needs-js{display:none!important}.appear,.line-in>span,.hero-pin{animation:none!important}'

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: FIRST }} />
        <noscript><style>{PLAIN}</style></noscript>
      </head>
      <body data-clarity-mask="true" data-visits={CLARITY || undefined}>
        <noscript><p className="fixed inset-x-3 bottom-3 z-50 mx-auto max-w-xl rounded-[14px] border border-line bg-panel px-5 py-3 text-center text-[0.95rem] text-ink">Most of the text is here. The parts you can press or try need JavaScript.</p></noscript>
        <div aria-hidden className="drops"><i /><i /><i /><i /></div>
        <Nav />
        <main id="main" tabIndex={-1} className="outline-none">{children}</main>
        <Footer />
        <Feedback />
        <Notes />
        <Visits />
        <PointerLight />
        <PageChange />
        <Sounds />
      </body>
    </html>
  )
}
