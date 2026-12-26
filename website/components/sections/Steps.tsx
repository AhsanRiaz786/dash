'use client'
import { motion } from 'motion/react'
import { useState } from 'react'
import { Shot, type ShotName } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { GLIDE, hold, useMedia, useStill } from '@/lib/motion'

const STEPS: { id: string; title: string; text: string; shot: ShotName; alt: string }[] = [
  { id: 'answers', title: 'Choose who answers', text: 'Dash uses the AI of Groq, Google or another company. It shows you how to get a key, and tests it.', shot: 'step-key', alt: 'Choosing a provider and testing a key' },
  { id: 'sound', title: 'Choose what it hears', text: 'The sound of your computer, or a microphone. A ring of light moves when it works.', shot: 'step-sound', alt: 'Choosing computer sound and checking it' },
  { id: 'about', title: 'Tell it about you', text: 'Your résumé, notes or a job description. The files stay on your computer.', shot: 'step-notes', alt: 'Adding a résumé and a few lines about yourself' },
  { id: 'controls', title: 'Learn three shortcuts', text: 'Listen, ask, hide. They work in any app, and you can change each one.', shot: 'step-controls', alt: 'Where answers appear, and three shortcuts to know' },
  { id: 'try', title: 'Try your first question', text: 'Ask one before you finish, so you know that everything works.', shot: 'step-try', alt: 'The first answer at the end of setup' },
]

/** On a wide screen the picture stands beside the steps. On a phone it opens under the one you press. */
export function Steps() {
  const [id, setId] = useState('answers'), still = useStill(), wide = useMedia('(min-width: 1024px)')
  return (
    <section className="border-t border-line bg-sunk/60">
      <div className="band wrap">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div><Words>Ready in five short steps.</Words><Rise className="lead mt-4 max-w-xl">No commands to type. The app shows you each step.</Rise></div>
          <Rise><Button href="/setup/" next>Read the setup guide</Button></Rise>
        </div>
        <div className="mt-12 grid items-start gap-8 lg:grid-cols-[0.8fr_1.35fr] lg:gap-14">
          <Rise as="ol" className="isolate grid gap-1.5">
            {STEPS.map(({ id: own, title, text, shot, alt }, i) => {
              const on = own === id
              return (
                <li key={own}>
                  <button type="button" aria-expanded={on} aria-controls={wide ? 'step-picture' : `under-${own}`} onClick={event => { if (!wide) hold(event.currentTarget); setId(own) }} className="group relative flex w-full gap-4 rounded-[18px] p-4 text-left sm:p-5">
                    {on && <motion.span layoutId="step" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[18px] border border-brand bg-panel shadow-[inset_0_1px_0_var(--gleam),var(--low)]" />}
                    <span className={`tnum grid size-8 shrink-0 place-items-center rounded-full font-[600] transition-[background-color,color,scale] duration-200 group-active:scale-90 ${on ? 'bg-brand text-over' : 'bg-line/70 text-soft group-hover:text-ink'}`}>{i + 1}</span>
                    <span><span className="block pt-0.5 font-display text-[1.2rem] font-[600] tracking-[-0.015em]">{title}</span><span className="mt-1 block text-[0.97rem] text-soft">{text}</span></span>
                  </button>
                  <div id={`under-${own}`} inert={!on || wide} data-fold className="grid transition-[grid-template-rows,opacity] duration-300 ease-settle lg:hidden" style={{ gridTemplateRows: on ? '1fr' : '0fr', opacity: on ? 1 : 0 }}><div className="overflow-hidden"><div className="pb-5 pt-2">{!wide && <Shot name={shot} alt={alt} className="shadow-none!" />}</div></div></div>
                </li>
              )
            })}
          </Rise>
          <Rise i={2} className="hidden lg:block">
            <div id="step-picture" className="grid items-start [&>*]:col-start-1 [&>*]:row-start-1">
              {STEPS.map(({ id: own, shot, alt }) => (
                <div key={own} aria-hidden={own !== id} className="ease-settle" style={{ transition: own === id ? 'opacity .3s .1s, transform .4s .1s' : 'opacity .1s, transform 0s .1s', opacity: own === id ? 1 : 0, transform: own === id ? 'none' : 'translateY(10px) scale(.985)', pointerEvents: own === id ? 'auto' : 'none' }}><Shot name={shot} alt={alt} /></div>
              ))}
            </div>
          </Rise>
        </div>
      </div>
    </section>
  )
}
