'use client'
import { motion } from 'motion/react'
import { Popover as P, RadioGroup as R } from 'radix-ui'
import { useRef, useState, type CSSProperties } from 'react'
import { ChevronDown } from '@/components/icons'
import { GLIDE, useStill } from '@/lib/motion'
import { THEMES, choose, useTheme } from '@/lib/theme'

/** A small picture of a theme, drawn from its own colours. */
const Small = ({ theme }: { theme: string }) => (
  <span data-theme={theme} className="absolute inset-0 bg-bg"><i className="mini-side" /><i className="mini-sun" /><i className="mini-spot" /><i className="mini-line bg-ink" /><i className="mini-line bg-line" /><i className="mini-line bg-warm" /></span>
)

/** Every theme as a picture of itself. One frame glides to the chosen one. */
export function ThemePicker({ id }: { id: string }) {
  const theme = useTheme(), still = useStill(), at = useRef<{ x: number; y: number } | undefined>(undefined)
  return (
    <R.Root value={theme} onValueChange={next => choose(next as typeof theme, at.current)} onPointerDown={event => { at.current = { x: event.clientX, y: event.clientY } }} onKeyDown={() => { at.current = undefined }} aria-label="Colours" className="grid grid-cols-3 gap-3">
      {THEMES.map(([name, label]) => (
        <R.Item key={name} value={name} className="group relative grid gap-1.5 rounded-[16px] p-1.5 text-center outline-none transition-transform active:scale-[0.97] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand">
          {theme === name && <motion.span aria-hidden layoutId={`theme-${id}`} transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 rounded-[16px] border-2 border-brand" />}
          <span className="relative block aspect-[8/5] overflow-hidden rounded-[11px] border border-line">
            {name === 'device' ? <><Small theme="light" /><span className="absolute inset-0 [clip-path:polygon(62%_0,100%_0,100%_100%,38%_100%)]"><Small theme="dark" /></span></> : <Small theme={name} />}
          </span>
          <span className="text-[0.82rem] font-[540] leading-tight text-soft group-data-[state=checked]:text-ink">{label}</span>
        </R.Item>
      ))}
    </R.Root>
  )
}

/** The button in the bar. The pictures open out of it. */
export function ThemeMenu() {
  const [open, setOpen] = useState(false)
  return (
    <P.Root open={open} onOpenChange={setOpen}>
      <P.Trigger aria-label="Colours" className="flex h-10 items-center gap-1 rounded-[12px] px-2.5 text-soft transition-colors hover:bg-ink/[0.06] hover:text-ink data-[state=open]:bg-ink/[0.06]">
        <span aria-hidden className="theme-dot" /><ChevronDown size={14} style={{ transform: open ? 'rotate(180deg)' : 'none' } as CSSProperties} className="transition-transform duration-300 ease-spring" />
      </P.Trigger>
      <P.Portal>
        <P.Content align="end" sideOffset={12} collisionPadding={12} className="pop z-50 w-[348px] max-w-[calc(100vw-24px)] rounded-[22px] border border-line bg-panel p-3.5 text-ink shadow-[inset_0_1px_0_var(--gleam),0_22px_50px_-20px_rgb(0_0_0/0.4)]"><ThemePicker id="bar" /></P.Content>
      </P.Portal>
    </P.Root>
  )
}
