import { OUT } from '@/lib/release'
import { AUTHOR, CODE, source } from '@/lib/site'
import Link from 'next/link'
import { FeedbackLink } from './Feedback'
import { Fluid } from './Fluid'
import { Letters } from './Letters'
import { FootMark } from './FootMark'

const GROUPS = [
  { title: 'Dash', links: [['What it does', '/features/'], ['Practice', '/practice/'], ['Get Dash', '/download/'], ['What’s new', '/whats-new/']] },
  { title: 'Help', links: [['Set up Dash', '/setup/'], ['Questions', '/questions/'], ['Report a problem', '#problem'], ['Suggest an idea', '#idea'], ['Leave a review', '#review']] },
  { title: 'Trust', links: [['Privacy', '/privacy/'], ...(OUT ? [['Source code', CODE]] : []), ['Licence', source('LICENSE')], ['Built with', '/licences.txt']] },
]

export const Footer = () => (
  <footer className="deep foot-stage"><Fluid />
    <div className="wrap grid grid-cols-2 gap-x-6 gap-y-10 pb-10 pt-16 md:grid-cols-[1.6fr_repeat(3,1fr)]">
      <div className="col-span-2 md:col-span-1">
        <p className="max-w-[15ch] font-display text-[clamp(1.7rem,1.3rem+1.4vw,2.5rem)] font-[500] leading-[1.08] tracking-[-0.035em]">See you in the next meeting.</p>
      </div>
      {GROUPS.map(({ title, links }) => (
        <nav key={title} aria-label={title}>
          <p className="text-[0.88rem] text-faint">{title}</p>
          <ul className="mt-3 grid gap-1">
            {links.map(([label, href]) => (
              <li key={label}>{href[0] === '#' ? <FeedbackLink kind={href.slice(1) as 'problem' | 'idea' | 'review'} className="foot"><Letters>{label}</Letters></FeedbackLink> : /^http|\.txt$/.test(href) ? <a href={href} target="_blank" rel="noreferrer" className="foot"><Letters>{label}</Letters></a> : <Link href={href} className="foot"><Letters>{label}</Letters></Link>}</li>
            ))}
          </ul>
        </nav>
      ))}
    </div>
    <div className="wrap flex flex-wrap justify-between gap-x-8 gap-y-2 py-7 text-[0.9rem] text-faint">
      <p>© 2026 <a href={AUTHOR.url} target="_blank" rel="noreferrer" className="text-soft underline decoration-line underline-offset-4 transition-colors hover:text-ink">{AUTHOR.name}</a>. Free to use. Not free to copy or resell.</p>
      <p>Many interviews forbid live help. Follow your interviewer&rsquo;s rules.</p>
    </div>
    <FootMark />
  </footer>
)
