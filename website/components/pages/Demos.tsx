'use client'
import { FileText, Hand, MousePointer2, SquareDashedMousePointer } from '@/components/icons'
import { motion } from 'motion/react'
import { useRef, useState, type CSSProperties, type PointerEvent, type ReactNode } from 'react'
import { countWords, Overlay } from '@/components/product/Overlay'
import { useTurn } from '@/components/product/useTurn'
import { LinkPill } from '@/components/ui/Button'
import { Segments, Slide } from '@/components/ui/Choice'
import { GLIDE, useStill } from '@/lib/motion'

/** What the detector in the app said about each sentence: is it a question for you, and how sure is it. */
const HEARD: [string, boolean, number][] = [['Can everybody hear me?', false, 99], ['How would you handle an angry customer?', true, 99], ['What happens if it rains?', true, 88], ['How soon can you start?', true, 77], ['Let me share my screen.', false, 99], ['Can you work on weekends?', true, 55]]

export function Sure() {
  const [least, setLeast] = useState(65)
  return (
    <div className="card p-5 sm:p-7">
      <p className="font-[600]">How sure must Dash be before it answers?</p>
      <div className="mt-3"><Slide label="How sure Dash must be" value={least} onValue={setLeast} low={50} high={99} unit="%" /></div>
      <ul className="mt-4" aria-live="polite">
        {HEARD.map(([text, question, sure]) => {
          const on = question && sure >= least
          return (
            <li key={text} className="flex min-h-[54px] items-center gap-3.5 border-t border-line py-2">
              <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden className="shrink-0"><path d={on ? 'M11 3a8 8 0 1 1 0 16a8 8 0 1 1 0-16' : 'M3 11h16'} fill="none" stroke={on ? 'var(--warm)' : 'var(--faint)'} strokeWidth="2.2" strokeLinecap="round" className={on ? 'pop' : ''} key={String(on)} /></svg>
              <span className={`flex-1 transition-colors duration-200 ${on ? '' : 'text-faint'}`}>{text}</span>
              <span className={`tnum shrink-0 text-[0.86rem] ${on ? 'font-[600] text-brand' : 'text-faint'}`}>{on ? 'Answers' : question ? `Only ${sure}% sure` : 'Small talk'}</span>
            </li>
          )
        })}
      </ul>
      <p className="mt-3 text-balance border-t border-line pt-4 text-[0.9rem] text-soft">Results from the detector in the app. It can be wrong, so you can always press the shortcut to ask.</p>
    </div>
  )
}

const BLOCKS = [
  { id: 'error', label: 'The error', ask: 'Part of the screen: an error', answer: "**What went wrong:** the list has three items, and the code asks for a fourth. Counting starts at 0, so the last one is `2`.\n\n**Fix:** use `orders[-1]` for the last order, or check the length first." },
  { id: 'chart', label: 'The chart', ask: 'Part of the screen: a chart', answer: '**What it shows:** orders per weekday. Thursday is the busiest, with about twice as many as Monday.\n\n**Worth asking:** is Thursday high every week, or was there an offer?' },
  { id: 'note', label: 'The note', ask: 'Part of the screen: a note', answer: '**In short:** the fridge delivery moves to Friday at 7:30, and someone with a key has to be there.\n\n**To do:** agree today who opens on Friday.' },
]
type Box = { x: number; y: number; w: number; h: number }

/** Draw a box around anything on this small screen, as the app lets you do on a real one. */
export function Draw() {
  const [id, setId] = useState('error'), [box, setBox] = useState<Box | null>(null), one = BLOCKS.find(b => b.id === id)!, turn = useTurn(one.ask, one.answer)
  const screen = useRef<HTMLDivElement>(null), from = useRef<{ x: number; y: number } | null>(null), parts = useRef<Record<string, HTMLDivElement | null>>({})
  const explain = (to: string) => { const next = BLOCKS.find(b => b.id === to)!; setId(to); turn.again(next.answer) }
  const around = (to: string) => { const a = screen.current!.getBoundingClientRect(), b = parts.current[to]!.getBoundingClientRect(); setBox({ x: b.left - a.left - 6, y: b.top - a.top - 6, w: b.width + 12, h: b.height + 12 }); explain(to) }
  const place = (event: PointerEvent) => { const a = screen.current!.getBoundingClientRect(); return { x: Math.max(0, Math.min(a.width, event.clientX - a.left)), y: Math.max(0, Math.min(a.height, event.clientY - a.top)) } }
  const move = (event: PointerEvent) => { if (!from.current) return; const to = place(event), a = from.current; setBox({ x: Math.min(a.x, to.x), y: Math.min(a.y, to.y), w: Math.abs(a.x - to.x), h: Math.abs(a.y - to.y) }) }
  const drop = (event: PointerEvent) => {
    if (!from.current) return
    from.current = null
    const area = screen.current!.getBoundingClientRect(), touched = (event.target as HTMLElement).closest<HTMLElement>('[data-block]')?.dataset.block
    if (!box || box.w * box.h < 900) return touched ? around(touched) : setBox(null)
    const shared = BLOCKS.map(({ id: own }) => { const b = parts.current[own]!.getBoundingClientRect(), x = b.left - area.left, y = b.top - area.top; return { own, size: Math.max(0, Math.min(box.x + box.w, x + b.width) - Math.max(box.x, x)) * Math.max(0, Math.min(box.y + box.h, y + b.height) - Math.max(box.y, y)) } }).sort((a, b) => b.size - a.size)[0]
    if (shared.size) explain(shared.own); else setBox(null)
  }
  const block = (own: string, className: string, children: ReactNode) => <div data-block={own} ref={element => { parts.current[own] = element }} className={`rounded-[13px] ${className}`}>{children}</div>
  return (
    <div className="grid items-start gap-5 lg:grid-cols-[1.45fr_1fr] lg:gap-8">
      <div>
        <div ref={screen} data-theme="light" onPointerDown={event => { if (event.pointerType === 'touch') return; from.current = place(event); setBox(null); event.currentTarget.setPointerCapture(event.pointerId) }} onPointerMove={move} onPointerUp={drop} onClick={event => { const own = (event.target as HTMLElement).closest<HTMLElement>('[data-block]')?.dataset.block; if (own && (event.nativeEvent as globalThis.PointerEvent).pointerType === 'touch') around(own) }}
          className="relative grid cursor-crosshair select-none gap-4 overflow-hidden rounded-[20px] border border-line bg-[#e9e9ec] p-4 text-[#1a1613] sm:grid-cols-[1.25fr_1fr] sm:p-6">
          {block('error', 'bg-[#17120f] p-4 font-mono text-[0.76rem] leading-[1.75] text-[#f5f0ec] sm:col-span-2 sm:text-[0.86rem]', <><p>orders = [&quot;bread&quot;, &quot;milk&quot;, &quot;eggs&quot;]</p><p>last = orders[3]</p><p className="mt-2 text-[#ff8fae]">IndexError: list index out of range</p></>)}
          {block('chart', 'bg-white p-4', <><p className="text-[0.86rem] text-[#57504c]">Orders per day</p><div className="mt-3 flex h-24 items-end gap-2.5">{[['Mon', 46], ['Tue', 58], ['Wed', 63], ['Thu', 96], ['Fri', 72]].map(([day, tall]) => <span key={day} className="flex-1 text-center text-[0.72rem] text-[#706864]"><span className="mb-1 block rounded-t-[5px] bg-[#2f6fb3]" style={{ height: Number(tall) * 0.7 }} />{day}</span>)}</div></>)}
          {block('note', 'bg-[#fff3c9] p-4 text-[0.94rem] leading-[1.5]', <><p className="font-[600]">Fridge delivery</p><p className="mt-1">Now Friday, 7:30. Someone with a key must be there!</p></>)}
          {box && <span aria-hidden className="pointer-events-none absolute left-0 top-0 rounded-[8px] border-2 border-warm bg-warm/10" style={{ width: box.w, height: box.h, transform: `translate(${box.x}px, ${box.y}px)` }} />}
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2.5"><span className="mr-1 flex items-center gap-2 text-[0.94rem] text-soft"><SquareDashedMousePointer size={17} className="hidden [@media(hover:hover)]:block" /><Hand size={17} className="[@media(hover:hover)]:hidden" /><span className="hidden [@media(hover:hover)]:inline">Draw a box, or pick:</span><span className="[@media(hover:hover)]:hidden">Tap one:</span></span>{BLOCKS.map(({ id: own, label }) => <LinkPill key={own} chosen={id === own} onClick={() => around(own)}>{label}</LinkPill>)}</div>
      </div>
      <Overlay phase={turn.phase} ask={one.ask} answer={one.answer.replaceAll('`', '')} shown={turn.shown} className="min-h-[310px]" />
    </div>
  )
}

const SHEETS = [
  { file: 'Refund rules.docx', text: 'Refunds within 30 days with a receipt. Food only if it was spoiled. Ask a manager above $50.' },
  { file: 'Opening checklist.md', text: 'Lights and heating at 7:15. Count the till. Check the cold shelf is below 5 degrees and write it down.' },
  { file: 'Team meeting.txt', text: 'Decided on Tuesday: Sunday opening starts in March. Lena plans the first three shifts.' },
]
/** The app's own search picked these passages for these questions. */
const FINDS = [
  { ask: 'Someone wants their money back after three weeks. What do we do?', at: 0, answer: "Refund them. Three weeks is inside our 30 days, as long as they have the receipt. If it is more than $50, a manager has to agree first." },
  { ask: 'How cold does the fridge have to be?', at: 1, answer: 'Below 5 degrees. We check the cold shelf every morning when we open, and write the number down.' },
  { ask: 'When do we start opening on Sundays?', at: 2, answer: 'In March. That was decided on Tuesday, and Lena plans the first three shifts.' },
]
export function Find() {
  const [at, setAt] = useState(0), still = useStill(), one = FINDS[at], turn = useTurn(one.ask, one.answer)
  return (
    <div>
      <div className="isolate grid gap-1">{FINDS.map(({ ask }, i) => <button key={ask} type="button" aria-pressed={at === i} onClick={() => { setAt(i); turn.again(FINDS[i].answer) }} className={`group relative flex min-h-12 items-center gap-3 rounded-[15px] px-4 py-2.5 text-left transition-[color,transform] duration-200 active:scale-[0.985] ${at === i ? '' : 'text-soft hover:text-ink'}`}>{at === i && <motion.span layoutId="find" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[15px] border border-brand bg-raised shadow-[inset_0_1px_0_var(--gleam),var(--low)]" />}<MousePointer2 size={16} className={at === i ? 'shrink-0 text-brand' : 'shrink-0 text-faint'} />{ask}</button>)}</div>
      <ul className="isolate mt-5 grid gap-2.5 sm:grid-cols-3">
        {SHEETS.map(({ file, text }, i) => (
          <li key={file} className="relative rounded-[16px] p-4">
            {i === one.at && <motion.span layoutId="sheet" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[16px] border border-warm/60 bg-tint" />}
            <p className="flex items-center gap-2 text-[0.88rem] font-[600]"><FileText size={15} className="shrink-0 text-brand" /><span className="min-w-0 break-words leading-tight">{file}</span></p><p className={`mt-2 text-[0.88rem] leading-[1.5] ${i === one.at ? 'text-soft' : 'text-faint'}`}>{text}</p>
          </li>
        ))}
      </ul>
      <Overlay phase={turn.phase} ask={one.ask} answer={one.answer} shown={turn.shown} from={`Looked up in ${SHEETS[one.at].file}`} className="mt-5 min-h-[250px]" />
    </div>
  )
}

const STYLES = {
  spoken: "A leap year keeps the calendar in step with the sun. Earth takes about 365 and a quarter days to go round, so we save up the quarters and add one day every four years.",
  points: '- **Earth needs 365¼ days** to go round the sun\n- The quarters add up to **one day in four years**\n- Without it, the seasons would slowly move',
  detailed: '**In short:** the extra day keeps the calendar in step with the sun.\n\n**Why:** Earth takes about 365 and a quarter days to go round. Four quarters make one day.\n\n**The exception:** a year that ends in 00 has the extra day only if 400 divides it, as in 2000.',
}
/** The settings of the answer window, on a pretend desktop. */
export function Playground() {
  const [size, setSize] = useState(14), [solid, setSolid] = useState(96), [wide, setWide] = useState(460), [corner, setCorner] = useState('top right'), [style, setStyle] = useState<keyof typeof STYLES>('spoken')
  const [up, side] = corner.split(' '), text = STYLES[style]
  return (
    <div className="overflow-hidden rounded-[24px] border border-line">
      <div className="relative h-[430px] overflow-hidden bg-[linear-gradient(140deg,#c9d8e8,#e9d9cf_55%,#f3c7ae)] sm:h-[460px]">
        <div aria-hidden className="absolute inset-x-[8%] bottom-0 top-[16%] rounded-t-[16px] border border-white/70 bg-white/75 p-6"><p className="font-display text-[1.3rem] font-[600] text-[#1a1613]">Why do we have leap years?</p>{[92, 84, 96, 70, 88, 60].map((w, i) => <span key={i} className="mt-4 block h-2.5 rounded-full bg-[#1a1613]/10" style={{ width: `${w}%` }} />)}</div>
        <div className={`absolute inset-0 flex p-4 sm:p-6 ${up === 'top' ? 'items-start' : 'items-end'} ${side === 'left' ? 'justify-start' : 'justify-end'}`}>
          {/* On a phone the pretend desktop is small, so the window keeps its share of it. */}
          <motion.div layout transition={GLIDE} style={{ width: `min(${wide}px, ${70 + (wide - 340) * 30 / 420}%)` }} className="[--fit:1] max-sm:[--fit:0.8]"><Overlay phase="done" ask="Why do we have leap years?" answer={text} shown={countWords(text)} style={{ fontSize: `calc(${size}px * var(--fit))`, background: `color-mix(in srgb, var(--panel) ${solid}%, transparent)`, ...(solid < 85 && { '--faint': 'var(--ink)', '--soft': 'var(--ink)' }) } as CSSProperties} /></motion.div>
        </div>
      </div>
      <div className="grid gap-x-10 gap-y-5 bg-panel p-5 sm:p-7 lg:grid-cols-3">
        {([['Text size', size, setSize, 11, 22, ''], ['Solidity', solid, setSolid, 60, 100, '%'], ['Width', wide, setWide, 340, 760, '']] as const).map(([label, value, set, low, high, unit]) => <div key={label}><p className="text-[0.94rem] text-soft">{label}</p><Slide label={label} value={value} onValue={set} low={low} high={high} unit={unit} /></div>)}
        <div><p className="mb-2 text-[0.94rem] text-soft">Style</p><Segments size="small" label="Answer style" value={style} onPick={to => setStyle(to as keyof typeof STYLES)} options={[{ id: 'spoken', label: 'Spoken' }, { id: 'points', label: 'Key points' }, { id: 'detailed', label: 'Detailed' }]} /></div>
        <div className="lg:col-span-2"><p className="mb-2 text-[0.94rem] text-soft">Corner</p><Segments fold size="small" label="Corner" value={corner} onPick={setCorner} options={['top left', 'top right', 'bottom left', 'bottom right'].map(id => ({ id, label: id.replace('top', 'Top').replace('bottom', 'Low') }))} /></div>
      </div>
    </div>
  )
}
