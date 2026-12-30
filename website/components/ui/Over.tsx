'use client'
import { CircleAlert, Info, X, type IconType } from '@/components/icons'
import { AnimatePresence, motion } from 'motion/react'
import { Dialog as D, DropdownMenu as M, Tooltip as T } from 'radix-ui'
import { useRef, useState, useSyncExternalStore, type ReactElement, type ReactNode } from 'react'
import { SOFT, useStill } from '@/lib/motion'
import { IconButton } from './Button'
import { Tick } from '@/components/ui/Tick'

const FLOAT = 'z-50 rounded-[16px] border border-line bg-panel text-ink shadow-[inset_0_1px_0_var(--gleam),0_22px_50px_-20px_rgb(0_0_0/0.4)]'

export type MenuItem = { label: string; icon: IconType; onPick: () => void; danger?: boolean; disabled?: boolean; keys?: string }

/** Opens out of its button. One highlight glides from row to row. */
export function Menu({ trigger, items, align = 'start' }: { trigger: ReactElement; items: MenuItem[]; align?: 'start' | 'end' }) {
  const [at, setAt] = useState(-1), still = useStill()
  return (
    <M.Root onOpenChange={() => setAt(-1)}>
      <M.Trigger asChild>{trigger}</M.Trigger>
      <M.Portal>
        <M.Content align={align} sideOffset={8} className={`pop isolate min-w-56 p-1.5 ${FLOAT}`}>
          {items.map(({ label, icon: Icon, onPick, danger, disabled, keys }, i) => (
            <M.Item key={label} disabled={disabled} onSelect={onPick} onFocus={() => setAt(i)} style={{ '--i': i } as React.CSSProperties}
              className={`appear relative flex h-10 cursor-pointer select-none items-center gap-2.5 rounded-[11px] px-3 text-[0.95rem] outline-none data-[disabled]:cursor-not-allowed data-[disabled]:opacity-45 ${danger ? 'text-bad' : ''}`}>
              {at === i && <motion.span layoutId="menu-row" transition={still ? { duration: 0 } : { type: 'spring', stiffness: 620, damping: 44, mass: 0.6 }} className={`absolute inset-0 -z-10 rounded-[11px] ${danger ? 'bg-bad-tint' : 'bg-sunk'}`} />}
              <Icon size={16} className="relative" /><span className="relative">{label}</span>
              {keys && <span className="relative ml-auto pl-6 text-[0.82rem] text-faint">{keys}</span>}
            </M.Item>
          ))}
        </M.Content>
      </M.Portal>
    </M.Root>
  )
}

/** Closing puts the keyboard back on whatever opened it. */
function useReturn() {
  const from = useRef<HTMLElement | null>(null)
  return {
    onOpenAutoFocus: () => { from.current = document.activeElement as HTMLElement | null },
    onCloseAutoFocus: (event: Event) => { event.preventDefault(); from.current?.focus() },
  }
}

const VEIL = 'fixed inset-0 z-50 bg-[#17120f]/45 backdrop-blur-[3px] data-[state=open]:animate-[veil_.2s_ease-out_both] data-[state=closed]:animate-[veil_.14s_ease-in_reverse_both]'

export function Dialog({ open, onOpen, title, note, children, actions }: { open: boolean; onOpen: (open: boolean) => void; title: string; note?: string; children?: ReactNode; actions?: ReactNode }) {
  const back = useReturn()
  return (
    <D.Root open={open} onOpenChange={onOpen}>
      <D.Portal>
        <D.Overlay className={VEIL}>
          <div className="grid min-h-full place-items-center p-5">
            <D.Content {...back} aria-modal {...(note ? {} : { 'aria-describedby': undefined })} className={`pop relative w-full max-w-md p-6 ${FLOAT} rounded-[22px]`}>
              <D.Title className="pr-10 text-[1.3rem]">{title}</D.Title>
              {note && <D.Description className="mt-2 text-soft">{note}</D.Description>}
              {children && <div className="mt-5">{children}</div>}
              {actions && <div className="mt-6 flex flex-wrap justify-end gap-2.5">{actions}</div>}
              <D.Close asChild><IconButton icon={X} label="Close" size={36} className="absolute! right-4 top-4" /></D.Close>
            </D.Content>
          </div>
        </D.Overlay>
      </D.Portal>
    </D.Root>
  )
}

export function Sheet({ open, onOpen, title, children, side = 'right' }: { open: boolean; onOpen: (open: boolean) => void; title: string; children: ReactNode; side?: 'right' | 'full' }) {
  const back = useReturn()
  return (
    <D.Root open={open} onOpenChange={onOpen}>
      <D.Portal>
        <D.Overlay className={VEIL} />
        <D.Content {...back} aria-modal aria-describedby={undefined} className={`fixed inset-y-0 right-0 z-50 flex w-full flex-col overflow-y-auto border-l border-line bg-bg text-ink data-[state=closed]:animate-[sheet_.18s_ease-in_reverse_both] data-[state=open]:animate-[sheet_.46s_var(--ease-settle)_both] ${side === 'full' ? '' : 'max-w-md'}`}>
          <div className="sticky top-0 z-10 flex h-[72px] shrink-0 items-center justify-between bg-bg/85 px-5 backdrop-blur-md">
            <D.Title className={side === 'full' ? 'sr-only' : 'text-[1.25rem]'}>{title}</D.Title>
            <D.Close asChild><IconButton icon={X} label="Close" size={44} className="ml-auto" /></D.Close>
          </div>
          <div className="flex flex-1 flex-col px-5 pb-8">{children}</div>
        </D.Content>
      </D.Portal>
    </D.Root>
  )
}

export function Tip({ text, children }: { text: string; children: ReactElement }) {
  return (
    <T.Provider delayDuration={260} skipDelayDuration={400}>
      <T.Root>
        <T.Trigger asChild>{children}</T.Trigger>
        <T.Portal><T.Content sideOffset={7} className="pop z-50 max-w-60 rounded-[10px] bg-[#2a2421] px-3 py-1.5 text-[0.85rem] leading-snug text-white shadow-lg">{text}</T.Content></T.Portal>
      </T.Root>
    </T.Provider>
  )
}

// ---- short messages at the bottom of the screen ----
type Note = { id: number; text: string; tone: 'good' | 'bad' | 'plain'; action?: { label: string; run: () => void } }
let notes: Note[] = [], count = 0
const heard = new Set<() => void>(), none: Note[] = []
const change = (next: Note[]) => { notes = next; heard.forEach(tell => tell()) }
const drop = (id: number) => change(notes.filter(note => note.id !== id))
export function say(text: string, tone: Note['tone'] = 'plain', action?: Note['action']) {
  const id = ++count
  // The same words twice are one message, shown a little longer.
  change([...notes.filter(note => note.text !== text), { id, text, tone, action }].slice(-3))
  setTimeout(() => drop(id), action ? 7000 : 4200)
}

export function Notes() {
  const list = useSyncExternalStore(tell => { heard.add(tell); return () => heard.delete(tell) }, () => notes, () => none), still = useStill()
  return (
    <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-6 z-[60] flex flex-col items-center gap-2 px-5">
      <AnimatePresence initial={false}>
        {list.map(({ id, text, tone, action }) => {
          const Icon = tone === 'bad' ? CircleAlert : Info
          return (
            <motion.div key={id} layout={!still} transition={still ? { duration: 0 } : SOFT} initial={{ opacity: 0, y: 24, scale: 0.95 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: 12, scale: 0.96, transition: { duration: 0.14 } }}
              className="pointer-events-auto flex max-w-full items-center gap-2.5 rounded-full border border-white/10 bg-[#2a2421] py-2 pl-4 pr-2 text-[0.94rem] text-white shadow-[inset_0_1px_0_rgb(255_255_255/0.1),0_16px_36px_-14px_rgb(0_0_0/0.5)]">
              {tone === 'good' ? <Tick size={21} className="tick-note" /> : <Icon size={17} className={tone === 'bad' ? 'text-[#ff8fae]' : 'text-[#ff8a57]'} />}
              <span className="min-w-0">{text}</span>
              {action && <button type="button" onClick={() => { action.run(); drop(id) }} className="h-8 rounded-full px-3 font-[600] text-[#ff8a57] transition hover:bg-white/10 active:scale-95">{action.label}</button>}
              <button type="button" aria-label="Dismiss" onClick={() => drop(id)} className="grid size-8 place-items-center rounded-full text-white/60 transition hover:bg-white/10 hover:text-white active:scale-90"><X size={15} /></button>
            </motion.div>
          )
        })}
      </AnimatePresence>
    </div>
  )
}
