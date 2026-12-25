'use client'
import { MousePointerClick, Shield, X } from '@/components/icons'
import { motion } from 'motion/react'
import { useState } from 'react'
import { RELEASE } from '@/lib/release'
import { GLIDE, useStill } from '@/lib/motion'

const FILE = RELEASE.file
const STEPS: [string, string][] = [
  ['Open the file', 'It is in your Downloads folder. If your browser asks first, choose Keep.'],
  ['Press More info', 'A blue window says “Windows protected your PC”. The words More info are under the text.'],
  ['Press Run anyway', 'The button appears at the bottom of the same window. Then press Install.'],
]

/** What Windows shows, drawn, with a ring round the thing to press. */
function Seen({ at, still }: { at: number; still: boolean }) {
  const spring = still ? { duration: 0 } : { ...GLIDE, delay: 0.12 }
  const Ring = () => <motion.span layoutId="press-here" transition={spring} className="absolute -inset-x-2 -inset-y-1.5 rounded-[9px] border-[3px] border-warm" />
  return (
    <div aria-hidden className="relative h-[268px] overflow-hidden rounded-[18px] border border-line bg-sunk text-[0.82rem]">
      <div className={`absolute inset-x-5 top-1/2 flex -translate-y-1/2 items-center gap-3 rounded-[13px] border border-line bg-raised p-3.5 text-ink transition-[opacity,transform] duration-300 ease-settle ${at ? 'pointer-events-none scale-95 opacity-0' : ''}`}>
        <span className="grid size-10 shrink-0 place-items-center rounded-[10px] bg-tint text-brand"><MousePointerClick size={20} /></span>
        <span className="relative min-w-0 flex-1"><span className="block truncate font-[600]">{FILE}</span><span className="block text-soft">Double-click</span>{at === 0 && <Ring />}</span>
      </div>
      <div className={`absolute inset-0 flex flex-col bg-[#0a63b8] p-5 text-white transition-[opacity,transform] duration-300 ease-settle ${at ? '' : 'pointer-events-none translate-y-3 opacity-0'}`}>
        <p className="flex items-start justify-between text-[1.12rem] font-[600] leading-tight">Windows protected your PC<X size={15} /></p>
        <p className="mt-3 leading-relaxed text-white/90">Microsoft Defender SmartScreen prevented an unrecognized app from starting. Running this app might put your PC at risk.</p>
        {at < 2
          ? <p className="mt-2.5"><span className="relative inline-block underline underline-offset-2">More info{at === 1 && <Ring />}</span></p>
          : <p className="appear mt-2.5 break-all leading-relaxed text-white/90">App: {FILE}<br />Publisher: Unknown publisher</p>}
        <p className="mt-auto flex justify-end gap-4">{at === 2 && <span className="relative border-2 border-white px-4 py-1">Run anyway<Ring /></span>}<span className="border-2 border-white/60 px-4 py-1 text-white/80">Don’t run</span></p>
      </div>
    </div>
  )
}

/** The three presses that open a new app without a paid certificate. Used beside the download and in the guide. */
export function Warning() {
  const [at, setAt] = useState(0), still = useStill()
  return (
    <div className="grid gap-x-9 gap-y-6 md:grid-cols-[1fr_1.05fr]">
      <ol className="isolate grid content-start gap-1">
        {STEPS.map(([title, text], i) => (
          <li key={title}>
            <button type="button" aria-pressed={at === i} onClick={() => setAt(i)} onFocus={() => setAt(i)} onPointerEnter={event => event.pointerType === 'mouse' && setAt(i)} className="group relative flex w-full gap-3.5 rounded-[14px] p-3 text-left">
              {at === i && <motion.span layoutId="warning-row" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[14px] bg-ink/[0.06]" />}
              <span className={`tnum mt-0.5 grid size-6 shrink-0 place-items-center rounded-full text-[0.82rem] font-[650] transition-colors duration-200 ${at === i ? 'bg-brand text-over' : 'bg-tint text-warm-ink'}`}>{i + 1}</span>
              <span><span className="block font-[600]">{title}</span><span className="block text-[0.95rem] text-soft">{text}</span></span>
            </button>
          </li>
        ))}
        <li className="mt-3 flex gap-3.5 px-3 text-[0.9rem] text-soft"><Shield size={17} className="mx-[3.5px] mt-0.5 shrink-0 text-brand" />Do this only for the file from our own download page.</li>
      </ol>
      <Seen at={at} still={still} />
    </div>
  )
}
