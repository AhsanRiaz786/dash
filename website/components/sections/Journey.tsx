'use client'
import { AudioLines, Cloud, FileText, Laptop, MessageCircle, Trash2, Type } from '@/components/icons'
import { animate, motion, useMotionValue, useMotionValueEvent, useScroll, useTransform, type MotionValue } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { Wave } from '@/components/product/Wave'
import { Button } from '@/components/ui/Button'
import { useMedia, useStill } from '@/lib/motion'

const PARTS = [
  { icon: AudioLines, title: 'Sound comes in', text: 'Dash hears what your computer plays, or your microphone.' },
  { icon: Type, title: 'It becomes text, here', text: 'Speech is understood on your own computer. The sound is thrown away.' },
  { icon: MessageCircle, title: 'The question leaves', text: 'In writing, with any notes that fit it, to the company you chose. The answer comes back.' },
]

/** `alone` is for a phone, where only one fits: the others wait unseen, and change over by themselves. */
function Part({ i, at, still, now, alone, ...part }: (typeof PARTS)[number] & { i: number; at: MotionValue<number>; still: boolean; now: number; alone: boolean }) {
  const from = i / 3, fill = useTransform(at, [from, Math.min(1, from + 0.33)], [0, 1]), Icon = part.icon, on = still || (alone ? i === now : i <= now)
  return (
    <motion.li aria-hidden={alone && !on} initial={false} animate={{ opacity: on ? 1 : alone ? 0 : 0.66, y: alone && !on ? (i < now ? -8 : 8) : 0 }} transition={still ? { duration: 0 } : { duration: on ? 0.28 : 0.14, delay: alone && on ? 0.1 : 0 }} className="relative pt-4">
      <span className="absolute inset-x-0 top-0 h-0.5 overflow-hidden rounded-full bg-line"><motion.span style={{ scaleX: still ? 1 : fill }} className="block h-full origin-left bg-warm" /></span>
      <h3 className="flex items-center gap-2.5 text-[1.2rem]"><Icon size={19} className="shrink-0 text-warm" />{part.title}</h3>
      <p className="mt-1.5 text-[0.97rem] text-soft">{part.text}</p>
    </motion.li>
  )
}

/** 0, and 1 from a point of the scroll on. The scroll only chooses: the change itself runs to its end. */
function usePast(at: MotionValue<number>, from: number) {
  const value = useMotionValue(0), goal = useRef(0)
  useMotionValueEvent(at, 'change', now => {
    const to = now >= from ? 1 : 0
    if (to !== goal.current) animate(value, goal.current = to, { duration: 0.26, ease: 'easeOut' })
  })
  return value
}

/** What stays and what leaves, told by the scroll. Three layers move at their own depth. */
export function Journey() {
  const ref = useRef<HTMLElement>(null), here = useRef<HTMLDivElement>(null), there = useRef<HTMLDivElement>(null), still = useStill(), wide = useMedia('(min-width: 900px)')
  const way = useMotionValue({ x: 0, y: 0 })
  useEffect(() => {
    const measure = () => {
      const a = here.current, b = there.current
      if (a && b) way.set({ x: b.offsetLeft + b.offsetWidth / 2 - a.offsetLeft - a.offsetWidth / 2, y: b.offsetTop + b.offsetHeight / 2 - a.offsetTop - a.offsetHeight / 2 + (b.offsetTop > a.offsetTop ? -14 : 0) })
    }
    const size = new ResizeObserver(measure)
    size.observe(here.current!)
    return () => size.disconnect()
  }, [way])
  const { scrollYProgress: at } = useScroll({ target: ref, offset: ['start start', 'end end'] })
  const far = useTransform(at, [0, 1], [40, -70]), room = useTransform(at, [0, 1], [14, -14])
  const silent = usePast(at, 0.35), gone = usePast(at, 0.38), slip = usePast(at, 0.38), near = usePast(at, 0.6), back = usePast(at, 0.81), answered = usePast(at, 0.78)
  const sound = useTransform(silent, [0, 0.6], [1, 0]), soundAt = useTransform(at, [0, 0.3], [wide ? -36 : -16, 0]), slipSize = useTransform(slip, [0, 1], [0.88, 1])
  const along = (from: number, long: number) => { const t = Math.max(0, Math.min(1, (at.get() - from) / long)); return t * t * (3 - 2 * t) }
  const travel = useTransform(() => { const now = along(0.62, 0.14), to = way.get(); return `translate(${to.x * now}px, ${to.y * now}px)` })
  const home = useTransform(() => { const left = 1 - along(0.8, 0.14), to = way.get(); return `translate(${to.x * left}px, ${to.y * left}px) scale(${1 - 0.3 * left})` })
  const provider = useTransform(near, [0, 1], [0.45, 1]), asked = useTransform(answered, [0, 1], [1, 0])
  // The bars only move while there is something to hear.
  const [loud, setLoud] = useState(false), [step, setStep] = useState(0)
  useMotionValueEvent(at, 'change', now => { setLoud(now > 0 && now < 0.38); setStep(Math.min(2, Math.floor(now * 3))) })
  const show = <T,>(value: MotionValue<T>, end: T) => (still ? end : value)
  return (
    <section ref={ref} className="tale deep relative" style={{ height: still ? 'auto' : '270vh' }}>
      <div className={`${still ? 'py-24' : 'sticky top-0 h-svh min-h-[600px]'} flex flex-col justify-center overflow-clip`}>
        <motion.div aria-hidden style={{ y: show(far, 0) }} className="stage-light absolute inset-0 bg-[radial-gradient(46%_50%_at_30%_46%,rgb(255_106_43/0.16),transparent_72%),radial-gradient(34%_44%_at_84%_44%,rgb(156_203_255/0.12),transparent_72%)]" />
        <div className="wrap relative pt-16">
          <div className="flex flex-wrap items-end justify-between gap-5">
            <h2 className="h-two">What stays, and what leaves.</h2>
            <span className="hidden pb-1 sm:block"><Button href="/privacy/" next>Read the privacy page</Button></span>
          </div>
          <motion.div aria-hidden data-tale style={{ y: show(room, 0) }} className="relative mt-8 grid h-[clamp(300px,calc(100svh-390px),372px)] gap-4 max-[899px]:grid-rows-[1.3fr_1fr] sm:mt-12 min-[900px]:h-[clamp(236px,calc(100svh-410px),360px)] min-[900px]:grid-cols-[1.5fr_1fr] min-[900px]:gap-20">
            <div ref={here} className="relative z-10 rounded-[28px] border border-line bg-raised/40 shadow-[inset_0_1px_0_var(--gleam)]">
              <p className="flex items-center gap-2 px-6 pt-5 text-[0.94rem] text-soft"><Laptop size={17} />Your computer<motion.span style={{ opacity: show(gone, 1) }} className="ml-auto flex items-center gap-1.5 text-[0.88rem] text-faint"><Trash2 size={15} />Sound deleted</motion.span></p>
              <motion.div style={{ opacity: show(sound, 0), x: show(soundAt, 0) }} className="absolute inset-x-8 top-1/2 -translate-y-1/2 sm:inset-x-16"><Wave on={loud && !still} className="h-20" /></motion.div>
              <div className="absolute inset-x-6 top-[58%] -translate-y-1/2 sm:inset-x-14 sm:top-1/2"><motion.div style={{ opacity: show(back, 1), transform: show(home, 'none') }} className="rounded-[18px] border border-line bg-panel floats px-5 py-4 shadow-[0_24px_50px_-18px_rgb(0_0_0/0.8)]"><span className="block text-[0.86rem] text-faint">The answer</span><span className="mt-0.5 block">Five days at most, back to the same card.</span></motion.div></div>
            </div>
            <motion.div ref={there} style={{ opacity: show(provider, 1) }} className="relative rounded-[28px] border border-line">
              <p className="flex items-center gap-2 px-6 pt-5 text-[0.94rem] text-soft max-[899px]:absolute max-[899px]:inset-x-0 max-[899px]:bottom-4"><Cloud size={17} />The company you chose</p>
              {still && <p className="mx-6 mt-5 rounded-[16px] bg-[#f5f0ec] px-5 py-3.5 font-[550] text-[#1a1613]">How long do refunds take?</p>}
              <p className="absolute inset-x-0 bottom-5 px-6 text-[0.88rem] text-faint max-[899px]:hidden">Groq, Gemini or your own</p>
            </motion.div>
            {!still && <motion.div style={{ opacity: slip, scale: slipSize }} className="pointer-events-none absolute inset-x-0 top-0 z-20 grid h-[calc(56.5%-9px)] place-items-center min-[900px]:h-full min-[900px]:w-[calc((100%-80px)*0.6)]">
              <motion.div style={{ transform: travel, opacity: asked }} className="grid justify-items-start gap-2"><p className="rounded-[16px] bg-[#f5f0ec] px-5 py-3.5 font-[550] floats text-[#1a1613] shadow-[0_24px_50px_-18px_rgb(0_0_0/0.8)] sm:text-[1.1rem]">How long do refunds take?</p><p className="ml-3 flex items-center gap-2 rounded-full border border-line bg-raised px-3 py-1 text-[0.84rem] text-soft"><FileText size={14} className="text-warm" />One line from Refund rules</p></motion.div>
            </motion.div>}
          </motion.div>
          <ol className={`mt-[clamp(24px,4.4svh,40px)] grid gap-x-8 gap-y-6 min-[900px]:grid-cols-3 ${still ? '' : 'max-[899px]:[&>li]:col-start-1 max-[899px]:[&>li]:row-start-1'}`}>{PARTS.map((part, i) => <Part key={part.title} {...part} i={i} at={at} still={still} now={step} alone={!wide} />)}</ol>
        </div>
      </div>
    </section>
  )
}
