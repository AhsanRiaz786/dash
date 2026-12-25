'use client'
import { BookOpen, Check, Code, MessagesSquare, Mic, Users, type LucideIcon } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { Shot, soon, type ShotName } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { useArrows } from '@/components/ui/Choice'
import { GLIDE, onceSeen, useStill } from '@/lib/motion'

type Use = { id: string; label: string; short: string; icon: LucideIcon; title: string; text: string; points: string[]; shot: ShotName; alt: string; href: string; more: string }
const USES: Use[] = [
  { id: 'practice', label: 'Practise alone', short: 'Alone', icon: Mic, title: 'Say it out loud before it counts.', text: 'Dash asks, you answer by voice or in writing, and it tells you what worked and what to change.', points: ['64 questions in eight topics', 'One sentence to try next time', 'Every round is kept in your history'], shot: 'practice', alt: 'Feedback in Dash: what worked, what to change, and a sentence to try', href: '/practice/', more: 'Practise a question here' },
  { id: 'mock', label: 'Mock interviews', short: 'Mock', icon: MessagesSquare, title: 'A full round, feedback at the end.', text: 'Paste the job description. Dash writes questions for that role and asks them one after another.', points: ['3, 5 or 8 questions in a row', 'Written for the job you want', 'Notes on every single answer'], shot: 'mock', alt: 'The second question of a mock interview in Dash', href: '/practice/#mock', more: 'Plan a mock interview' },
  { id: 'study', label: 'Study', short: 'Study', icon: BookOpen, title: 'Ask your own course notes.', text: 'Add papers, course notes and exercises. Dash finds the passage that fits and explains it the way you like.', points: ['Reads PDF, Word, text and code files', 'Each answer names the file it was looked up in', 'Short, medium or long answers'], shot: 'study', alt: 'A question about cells, answered in Dash from the course notes of the student', href: '/features/#documents', more: 'Try the notes search' },
  { id: 'meetings', label: 'Meetings', short: 'Meetings', icon: Users, title: 'Find the detail while they ask.', text: 'In calls where help is welcome, Dash looks through your notes when someone asks, and opens a short answer.', points: ['Works with any app that plays sound', 'Never takes the keyboard from you', 'Tell the others that you use it'], shot: 'meeting', alt: 'A question from a meeting, answered in Dash from the notes of Monday planning', href: '/features/#live', more: 'See what it answers' },
  { id: 'code', label: 'Code on screen', short: 'Code', icon: Code, title: 'Explain the code in front of you.', text: 'Select an error or draw a box around a diagram, press one shortcut, and read what it means.', points: ['Any app, no plug-in', 'Code comes with a copy button', 'The clipboard stays as it was'], shot: 'code', alt: 'A piece of code explained in Dash, with its cost', href: '/features/#anywhere', more: 'Draw a box yourself' },
]

export function Covers() {
  const [id, setId] = useState('practice'), still = useStill(), use = USES.find(u => u.id === id)!, { onKeyDown, keep } = useArrows(USES.map(u => u.id), id, setId), here = useRef<HTMLElement>(null)
  // The other pictures come early, so no tab opens on an empty frame.
  useEffect(() => onceSeen(here.current!, () => USES.forEach(u => soon(u.shot)), '300px 0px'), [])
  return (
    <section ref={here} className="band wrap">
      <Words>What you can use it for.</Words>
      <Rise className="mt-9 sm:mt-11">
        <div role="tablist" aria-label="Uses" onKeyDown={onKeyDown} className="relative z-10 flex px-4 sm:px-6">
          {USES.map(({ id: own, label, short, icon: Icon }, i) => {
            const on = own === id
            return (
              <button key={own} ref={keep(own)} type="button" role="tab" aria-selected={on} aria-controls="uses" aria-label={label} tabIndex={on ? 0 : -1} onClick={() => setId(own)}
                className={`group relative flex min-w-0 flex-1 flex-col items-center justify-center gap-1 pb-2.5 pt-3 text-[0.76rem] font-[550] transition-colors duration-200 sm:h-[60px] sm:flex-row sm:gap-2 sm:py-0 sm:text-[0.94rem] lg:flex-none lg:gap-2.5 lg:px-5 lg:text-[0.98rem] ${on ? 'text-ink' : 'text-soft hover:text-ink'}`}>
                {on && <motion.span layoutId="folder" transition={still ? { duration: 0 } : GLIDE} className={`folder absolute inset-x-0 -bottom-px top-0 -z-10 ${i ? '' : 'before:hidden'} ${i === USES.length - 1 ? 'max-lg:after:hidden' : ''}`} style={{ borderRadius: '18px 18px 0 0' }} />}
                <Icon size={18} className={`transition-transform duration-300 ease-spring group-hover:scale-110 group-active:scale-90 ${on ? 'text-brand' : ''}`} />
                <span className="lg:hidden">{short}</span><span className="hidden lg:inline">{label}</span>
              </button>
            )
          })}
        </div>
        <div id="uses" role="tabpanel" aria-label={use.label} className="card grid overflow-hidden">
          <AnimatePresence initial={false} mode="popLayout">
            <motion.div key={id} initial={still ? false : { opacity: 0, y: 14, filter: 'blur(4px)' }} animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} exit={{ opacity: 0, transition: { duration: still ? 0 : 0.09 } }} transition={{ type: 'spring', stiffness: 300, damping: 34, delay: still ? 0 : 0.09 }} className="grid items-center gap-8 p-5 sm:p-9 lg:min-h-[520px] lg:grid-cols-[1fr_1.5fr] lg:gap-12 lg:p-11">
              <div>
                <h3 className="text-[clamp(1.6rem,1.3rem+1.1vw,2.2rem)] tracking-[-0.03em]">{use.title}</h3>
                <p className="mt-3.5 text-soft">{use.text}</p>
                <ul className="mt-6 grid gap-2.5">{use.points.map(point => <li key={point} className="flex gap-3"><Check size={18} strokeWidth={2.6} className="mt-1 shrink-0 text-brand" />{point}</li>)}</ul>
                <div className="mt-8"><Button href={use.href} next>{use.more}</Button></div>
              </div>
              <Shot name={use.shot} alt={use.alt} />
            </motion.div>
          </AnimatePresence>
        </div>
      </Rise>
    </section>
  )
}
