'use client'
import { ChevronsDown, CalendarPlus, Check, ArrowUp, ChevronRight, Circle, CornerUpLeft, Eye, RotateCcw, Shuffle } from '@/components/icons'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Shot } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { Button, LinkPill } from '@/components/ui/Button'
import { Segments, Select } from '@/components/ui/Choice'
import { DatePicker, TimePicker, TIMES } from '@/components/ui/Dates'
import { Area, SearchBox } from '@/components/ui/Field'
import { say } from '@/components/ui/Over'
import { Empty } from '@/components/ui/Show'
import { saveEvent } from '@/lib/calendar'
import { isStill } from '@/lib/motion'
import { OUT } from '@/lib/release'

export type Bank = { topic: string; questions: { ask: string; cover: string }[] }[]

const brief = (text: string) => text.length > 48 ? `${text.slice(0, 48)}…` : text
/** The first four topics fit any job, the rest are for programmers. */
const GROUPS: [string, number, number][] = [['Any job', 0, 4], ['Programming', 4, 8]]

/** One real question from the app. The visitor answers and checks it against what a strong answer covers. */
function Try({ bank, wanted }: { bank: Bank; wanted?: { topic: number; at: number } }) {
  const [topic, setTopic] = useState(0), [places, setPlaces] = useState<Record<number, number>>({}), [left, setLeft] = useState<{ topic: number; at: number; ask: string }>(), [drafts, setDrafts] = useState<Record<string, string>>({}), [open, setOpen] = useState(false), [has, setHas] = useState<string[]>([])
  // Each topic opens where it was left.
  const { questions } = bank[topic], at = places[topic] ?? 0, one = questions[at % questions.length], said = drafts[one.ask] ?? '', parts = one.cover.replace(/\.$/, '').split(/, (?:and )?/), count = said.trim().split(/\s+/).filter(Boolean).length
  // A second click on the way back must not land on the button that takes its place.
  const moved = useRef(0)
  const clear = () => {
    if (Date.now() - moved.current < 700) return
    const { ask } = one
    setDrafts({ ...drafts, [ask]: '' }); setOpen(false); setHas([]); read()
    say('Your answer is cleared', 'plain', { label: 'Undo', run: () => setDrafts(now => ({ ...now, [ask]: said })) })
  }
  const move = (to: number, next = places[to] ?? 0) => {
    moved.current = Date.now()
    if (said.trim()) setLeft({ topic, at, ask: one.ask })
    setTopic(to); setPlaces({ ...places, [to]: next }); setOpen(false); setHas([])
  }
  // A question picked from the list below.
  const [taken, setTaken] = useState(wanted)
  if (wanted !== taken) { setTaken(wanted); if (wanted) move(wanted.topic, wanted.at) }
  useEffect(() => { if (wanted) top.current!.focus({ preventScroll: true }) }, [wanted])
  // The button that was pressed goes away, so the keyboard goes to the question.
  const read = () => setTimeout(() => top.current?.focus({ preventScroll: true }))
  // The points open below the button, so they are brought into view, and the keyboard goes along.
  // The question stays readable below the header.
  const top = useRef<HTMLParagraphElement>(null)
  const before = useRef(one.ask)
  useEffect(() => {
    if (before.current === one.ask) return
    before.current = one.ask
    const over = top.current!.getBoundingClientRect().top - 96
    if (over < 0) scrollBy({ top: over, behavior: isStill() ? 'auto' : 'smooth' })
  }, [one.ask])
  const points = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    points.current!.focus({ preventScroll: true })
    const more = Math.min(points.current!.getBoundingClientRect().bottom - innerHeight + 24, top.current!.getBoundingClientRect().top - 96)
    if (more > 0) scrollBy({ top: more, behavior: isStill() ? 'auto' : 'smooth' })
  }, [open])
  return (
    <div className="card overflow-hidden">
      <div className="deep stage p-6 sm:p-9">
        <div className="sm:hidden"><Select wide label="Topic" value={String(topic)} onPick={to => move(Number(to))} options={bank.map(({ topic: name }, i) => ({ id: String(i), label: name }))} /></div>
        <div className="grid gap-y-3 max-sm:hidden">{GROUPS.map(([group, from, to]) => <div key={group} className="grid grid-cols-[104px_1fr] items-baseline"><p className="text-[0.86rem] text-faint">{group}</p><div className="flex flex-wrap gap-2">{bank.slice(from, to).map(({ topic: name }, i) => <LinkPill key={name} chosen={from + i === topic} onClick={() => { if (from + i !== topic) move(from + i) }}>{name}</LinkPill>)}</div></div>)}</div>
        <div aria-live="polite"><p key={one.ask} ref={top} tabIndex={-1} className="appear mt-6 min-h-[2.3em] max-w-3xl font-display sm:mt-9 text-[clamp(1.6rem,1.2rem+1.8vw,2.6rem)] font-[600] leading-[1.12] tracking-[-0.01em] outline-none">{one.ask}</p></div>
      </div>
      <div className="grid gap-5 p-6 sm:p-9">
        <Area id="answer" aria-label="Your answer" placeholder="Say it out loud, then write down what you said." value={said} onChange={event => setDrafts({ ...drafts, [one.ask]: event.target.value })} note={count ? `${count} ${count === 1 ? 'word' : 'words'}. Spoken answers work best between 60 and 100.` : 'Nothing you write here leaves this page.'} />
        <div className="flex flex-wrap gap-2.5">
          <Button kind="main" icon={Eye} onClick={() => setOpen(true)} disabled={open}>Show the key points</Button>
          <Button icon={Shuffle} onClick={() => move(topic, at + 1)}>Another question</Button>
          {left && left.ask !== one.ask && drafts[left.ask]?.trim() && <Button kind="ghost" icon={CornerUpLeft} onClick={() => { move(left.topic, left.at); read() }}>Back to my answer</Button>}
          {said && <Button kind="ghost" icon={RotateCcw} onClick={clear}>Start again</Button>}
        </div>
        {open && (
          <div ref={points} tabIndex={-1} role="group" aria-label="What a strong answer covers" className="appear border-t border-line pt-5 outline-none">
            <p className="font-[600]">A strong answer covers these. Tick what you said.</p>
            <ul className="mt-3 flex flex-wrap gap-2">
              {parts.map(part => { const on = has.includes(part); return <li key={part}><button type="button" aria-pressed={on} onClick={() => setHas(on ? has.filter(p => p !== part) : [...has, part])} className={`inline-flex min-h-10 items-center gap-2 rounded-[12px] border px-3.5 py-2 text-left text-[0.95rem] transition-[background-color,border-color,transform] duration-200 active:scale-95 ${on ? 'border-good/50 bg-good/12' : 'border-line bg-raised hover:border-faint/50'}`}>{on ? <Check size={16} className="pop shrink-0 text-good" /> : <Circle size={16} className="shrink-0 text-faint" />}{part.charAt(0).toUpperCase() + part.slice(1)}</button></li> })}
            </ul>
            <p className="mt-4 text-[0.95rem] text-soft" aria-live="polite">{has.length === parts.length ? 'You had all of it. Say it once more without looking.' : has.length ? `${has.length} of ${parts.length}. Add the rest and say it again.` : 'In the app, Dash listens to your answer and does this for you.'}</p>
          </div>
        )}
      </div>
    </div>
  )
}

const HINTS = ['cache', 'team', 'hash', 'weakness']
function Bank_({ bank, onPractise }: { bank: Bank; onPractise: (topic: number, at: number) => void }) {
  const [topic, setTopic] = useState('all'), [words, setWords] = useState(''), [all, setAll] = useState(false), list = useRef<HTMLUListElement>(null)
  const about = useMemo(() => bank.flatMap((b, i) => b.questions.map((q, at) => ({ ...q, topic: b.topic, place: [i, at] as const }))).filter(q => `${q.ask} ${q.cover}`.toLowerCase().includes(words.trim().toLowerCase())), [bank, words])
  const short = !all && topic === 'all' && !words, found = about.filter(q => topic === 'all' || q.topic === topic), total = bank.reduce((sum, b) => sum + b.questions.length, 0)
  return (
    <section className="border-y border-line bg-sunk/60">
      <div className="band wrap">
        <Words className="h-two">{`All ${total} questions, ready to try.`}</Words>
        <Rise className="lead mt-4">Press one to answer it at the top of this page.</Rise>
        <Rise className="mt-8"><SearchBox label="Search the practice questions" hints={HINTS} value={words} onValue={setWords} count={`${found.length} found`} /></Rise>
        <Rise className="mt-4 flex flex-wrap gap-2"><LinkPill chosen={topic === 'all'} onClick={() => setTopic('all')}>All</LinkPill>{bank.map(b => <LinkPill key={b.topic} chosen={topic === b.topic} onClick={() => setTopic(b.topic)}>{b.topic}</LinkPill>)}</Rise>
        <ul ref={list} tabIndex={-1} aria-label="Questions" className="mt-6 grid gap-x-12 outline-none md:grid-cols-2">{(short ? found.filter(q => q.place[1] < 2) : found).map(q => <li key={q.ask} className="appear border-t border-line"><button type="button" onClick={() => onPractise(...q.place)} className="group flex w-full items-center gap-4 rounded-[12px] py-4 text-left transition-transform duration-200 active:scale-[0.99]"><span className="min-w-0 flex-1"><span className="block font-[550]">{q.ask}</span><span className="mt-0.5 block text-[0.92rem] text-soft">{q.cover.replace(/\.$/, '')}</span></span><span className="flex shrink-0 items-center gap-2 text-[0.88rem] text-brand"><span className="opacity-0 transition-opacity duration-200 group-hover:opacity-100 group-focus-visible:opacity-100 max-sm:sr-only">Practise</span><ArrowUp size={18} className="text-faint transition-[transform,color] duration-200 ease-spring group-hover:-translate-y-0.5 group-hover:text-brand" /></span></button></li>)}</ul>
        {short && <div className="mt-8 flex justify-center"><Button icon={ChevronsDown} onClick={() => { setAll(true); list.current?.focus({ preventScroll: true }) }}>{`Show all ${total}`}</Button></div>}
        {!found.length && <Empty title={about.length ? `Nothing in ${topic} mentions “${brief(words)}”` : `No question mentions “${brief(words)}”`} note={about.length ? 'Another topic does.' : 'In the app you can add your own.'}>{about.length > 0 && <Button size="small" icon={ChevronsDown} onClick={() => { setTopic('all'); list.current?.focus({ preventScroll: true }) }}>{`Show ${about.length} in all topics`}</Button>}</Empty>}
      </div>
    </section>
  )
}

function Plan() {
  const [day, setDay] = useState<Date>(), [time, setTime] = useState('18:00'), [size, setSize] = useState('5'), [wrong, setWrong] = useState('')
  const now = new Date(), minute = now.toTimeString().slice(0, 5), isToday = (one?: Date) => one?.toDateString() === now.toDateString(), clock = isToday(day) ? minute : ''
  // Late in the evening today has no time left, so the calendar begins tomorrow.
  const earliest = new Date(now.getFullYear(), now.getMonth(), now.getDate() + (minute >= TIMES[TIMES.length - 1] ? 1 : 0))
  const pick = (to: Date) => { setDay(to); setWrong(''); if (isToday(to) && time <= minute) setTime(TIMES.find(one => one > minute)!) }
  const save = () => {
    if (!day) { setWrong('Pick a day first.'); return document.getElementById('plan-day')?.focus() }
    if (time <= clock) return setWrong('That time has passed today. Pick a later one.')
    const [hour, half] = time.split(':').map(Number), from = new Date(day)
    from.setHours(hour, half)
    saveEvent({ file: 'mock-interview', title: `Mock interview, ${size} questions`, about: OUT ? 'Open Dash, choose Practice, then Mock interview.' : `Answer ${size} questions out loud at ${location.origin}/practice/`, from, minutes: Number(size) * 4 })
  }
  return (
    <div className="card mt-9 p-6">
      <h3 className="text-[1.25rem]">Put one in your calendar</h3>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <DatePicker id="plan-day" label="Day" earliest={earliest} value={day} onPick={pick} error={wrong && !day ? wrong : undefined} />
        <TimePicker label="Time" value={time} after={clock} onPick={to => { setTime(to); setWrong('') }} />
      </div>
      {wrong && <p id="plan-day-wrong" role="alert" className="appear mt-2 text-[0.88rem] text-bad">{wrong}</p>}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-4"><span className="flex items-center gap-3"><span className="text-[0.94rem] text-soft">Questions</span><Segments label="Questions" value={size} onPick={setSize} options={['3', '5', '8'].map(id => ({ id, label: id }))} /></span><Button icon={CalendarPlus} onClick={save}>Add to calendar</Button></div>
    </div>
  )
}

export function Practice({ bank }: { bank: Bank }) {
  const [wanted, setWanted] = useState<{ topic: number; at: number }>()
  const practise = (topic: number, at: number) => {
    setWanted({ topic, at })
    document.getElementById('start')!.scrollIntoView({ behavior: isStill() ? 'auto' : 'smooth' })
  }
  return (
    <>
      <section id="start" className="wrap pb-[clamp(76px,10vw,148px)]"><Rise><Try bank={bank} wanted={wanted} /></Rise></section>
      <section id="mock" className="deep">
        <div className="band wrap grid items-center gap-12 lg:grid-cols-[1fr_1.2fr] lg:gap-16">
          <div>
            <Words className="h-two">A mock interview for the job you want.</Words>
            <Rise className="lead mt-5">Paste the job description into Dash. It writes the questions, asks them one by one, and waits with the feedback until the end.</Rise>
            <Rise as="ol" className="mt-6 grid gap-2.5 text-soft">{['Paste the job description', 'Answer 3, 5 or 8 questions out loud', 'Read what worked and what to change'].map(text => <li key={text} className="flex gap-3"><ChevronRight size={19} className="mt-1 shrink-0 text-warm" />{text}</li>)}</Rise>
            <Rise><Plan /></Rise>
          </div>
          <Rise i={2}><Shot name="mock" alt="A mock interview in Dash, second question of five" /></Rise>
        </div>
      </section>
      <Bank_ bank={bank} onPractise={practise} />
    </>
  )
}
