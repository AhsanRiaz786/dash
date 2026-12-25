'use client'
import type { LucideIcon } from 'lucide-react'
import { motion } from 'motion/react'
import { useId } from 'react'
import { GLIDE, useStill } from '@/lib/motion'

export type Place = { id: string; label: string; icon: LucideIcon }
type Props = { places: Place[]; value: string; onPick: (id: string) => void; label: string }

export function Sidebar({ places, value, onPick, label }: Props) {
  const group = useId(), still = useStill()
  return (
    <nav aria-label={label} className="grid w-full gap-1 rounded-[18px] border border-line bg-panel p-2">
      {places.map(({ id, label, icon: Icon }) => (
        <button key={id} type="button" aria-current={id === value ? 'page' : undefined} onClick={() => onPick(id)} className={`relative isolate flex h-11 items-center gap-3 rounded-[12px] px-3.5 text-left text-[0.96rem] font-[550] transition-[color,transform] active:scale-[0.98] ${id === value ? 'text-ink' : 'text-soft hover:text-ink'}`}>
          {id === value && <motion.span layoutId={group} transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[12px] border border-line bg-raised shadow-[inset_0_1px_0_var(--gleam),0_1px_3px_rgb(26_22_19/0.08)]" />}
          <Icon size={18} className={`relative ${id === value ? 'text-brand' : ''}`} /><span className="relative">{label}</span>
        </button>
      ))}
    </nav>
  )
}

export function TabBar({ places, value, onPick, label }: Props) {
  const group = useId(), still = useStill()
  return (
    <nav aria-label={label} className="flex w-full rounded-[22px] border border-line bg-panel p-1.5 shadow-[inset_0_1px_0_var(--gleam),var(--low)]">
      {places.map(({ id, label, icon: Icon }) => (
        <button key={id} type="button" aria-current={id === value ? 'page' : undefined} onClick={() => onPick(id)} className={`relative isolate grid min-w-0 flex-1 justify-items-center gap-1 rounded-[16px] px-1 py-2 text-[0.74rem] font-[550] transition-[color,transform] active:scale-95 ${id === value ? 'text-brand' : 'text-soft'}`}>
          {id === value && <motion.span layoutId={group} transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[16px] bg-tint" />}
          <Icon size={20} className="relative" /><span className="relative max-w-full truncate">{label}</span>
        </button>
      ))}
    </nav>
  )
}
