'use client'
import { motion } from 'motion/react'
import { useState } from 'react'
import { Shot } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { useArrows } from '@/components/ui/Choice'
import { GLIDE, useStill } from '@/lib/motion'

const STEPS = [
  { id: 'key', title: 'Choose who answers', text: 'Pick Groq, Gemini, Ollama or your own provider. Paste a key once and Dash tests it.', shot: 'step-key', alt: 'Choosing a provider and testing a key' },
  { id: 'sound', title: 'Choose what it hears', text: 'The sound of your computer or a microphone. A line of light moves when it works.', shot: 'step-sound', alt: 'Checking the sound source' },
  { id: 'notes', title: 'Add what you know', text: 'Your résumé, notes or a job description. The files stay on your computer.', shot: 'step-notes', alt: 'Adding a résumé during setup' },
  { id: 'ask', title: 'Try your first question', text: 'Ask one before you finish, so you know that everything works.', shot: 'step-try', alt: 'The first answer at the end of setup' },
]

export function Steps() {
  const [id, setId] = useState('key'), still = useStill(), { onKeyDown, keep } = useArrows(STEPS.map(s => s.id), id, setId)
  return (
    <section className="border-t border-line bg-sunk/60">
      <div className="band wrap">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div><Words>Ready in four steps.</Words><Rise className="lead mt-4 max-w-xl">No terminal and no settings files. The app walks you through it.</Rise></div>
          <Rise><Button href="/setup/" next>Read the setup guide</Button></Rise>
        </div>
        <div className="mt-12 grid gap-8 lg:grid-cols-[0.8fr_1.35fr] lg:gap-12">
          <Rise>
            <div role="tablist" aria-label="Steps" aria-orientation="vertical" onKeyDown={onKeyDown} className="grid gap-1.5">
              {STEPS.map(({ id: own, title, text }, i) => {
                const on = own === id
                return (
                  <button key={own} ref={keep(own)} type="button" role="tab" id={`step-${own}`} aria-selected={on} aria-controls="step-picture" tabIndex={on ? 0 : -1} onClick={() => setId(own)} className="group relative flex gap-4 rounded-[18px] p-4 text-left transition-transform active:scale-[0.99] sm:p-5">
                    {on && <motion.span layoutId="step" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 rounded-[18px] border border-line bg-panel shadow-[inset_0_1px_0_var(--gleam),var(--low)]" />}
                    <span className={`tnum relative grid size-8 shrink-0 place-items-center rounded-full font-[600] transition-colors duration-200 ${on ? 'bg-brand text-over' : 'bg-line/70 text-soft'}`}>{i + 1}</span>
                    <span className="relative"><span className="block pt-0.5 font-display text-[1.2rem] font-[600] tracking-[-0.015em]">{title}</span><span className="mt-1 block text-[0.97rem] text-soft">{text}</span></span>
                  </button>
                )
              })}
            </div>
          </Rise>
          <Rise i={2}>
            <div id="step-picture" role="tabpanel" aria-labelledby={`step-${id}`} className="grid [&>*]:col-start-1 [&>*]:row-start-1">
              {STEPS.map(({ id: own, shot, alt }) => (
                <div key={own} aria-hidden={own !== id} className="transition-[opacity,transform] duration-300 ease-settle" style={{ opacity: own === id ? 1 : 0, transform: own === id ? 'none' : 'translateY(10px) scale(.985)', pointerEvents: own === id ? 'auto' : 'none' }}><Shot name={shot} alt={alt} /></div>
              ))}
            </div>
          </Rise>
        </div>
      </div>
    </section>
  )
}
