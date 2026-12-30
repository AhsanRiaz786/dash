import { siGooglemeet, siWebex, siZoom } from 'simple-icons'
import { Discord, Slack, Teams, WhatsApp } from '@/components/icons'
import { Rise } from '@/components/Rise'
import { Thread } from '@/components/Thread'

const mark = (path: string) => function Logo({ size = 24 }: { size?: number }) { return <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden><path d={path} /></svg> }
const APPS = [
  { name: 'Zoom', Logo: mark(siZoom.path), hue: '#0b5cff' }, { name: 'Microsoft Teams', Logo: Teams, hue: '#5b5fc7' },
  { name: 'Google Meet', Logo: mark(siGooglemeet.path), hue: '#00897b' }, { name: 'Webex', Logo: mark(siWebex.path), hue: '#0a7a5c' },
  { name: 'Slack', Logo: Slack, hue: '#7a2a7b' }, { name: 'Discord', Logo: Discord, hue: '#5865f2' }, { name: 'WhatsApp', Logo: WhatsApp, hue: '#128c4b' },
]

/** The programs people have their calls in. Dash hears the sound of the computer, so it needs no link with any of them. */
export const Works = () => (
  <section className="relative isolate overflow-x-clip pt-[clamp(200px,24vw,330px)]"><Thread way="said" className="thread-top" /><div className="wrap">
    <Rise className="text-center text-soft">Dash hears what your computer plays, so your call can be in any of these.</Rise>
    <ul className="mt-6 flex flex-wrap justify-center gap-2.5">
      {APPS.map(({ name, Logo, hue }, i) => (
        <Rise as="li" key={name} i={i} className="app-mark" style={{ '--hue': hue } as React.CSSProperties}><Logo size={22} /><span>{name}</span></Rise>
      ))}
    </ul>
  </div></section>
)
