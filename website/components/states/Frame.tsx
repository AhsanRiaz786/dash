import type { ReactNode } from 'react'
import { say } from '@/components/ui/Over'

/** The buttons on this page show how they look and feel. Pressing one says so, instead of doing nothing. */
export const sample = () => say('This one is a sample. On its own page it does its work.')

/** One group of parts on the states page. */
export const Group = ({ id, title, children }: { id: string; title: string; children: ReactNode }) => (
  <section id={id} className="border-t border-line py-14"><h2 className="text-[1.9rem]">{title}</h2><div className="mt-8 grid gap-10">{children}</div></section>
)
export const Row = ({ name, children, wide }: { name: string; children: ReactNode; wide?: boolean }) => (
  <div className="grid gap-x-10 gap-y-4 lg:grid-cols-[180px_1fr]"><h3 className="pt-1 font-sans text-[0.96rem] font-[550] tracking-normal text-soft">{name}</h3><div className={wide ? 'grid min-w-0 gap-4' : 'flex min-w-0 flex-wrap items-start gap-4'}>{children}</div></div>
)
/** A state with its name under it. */
export const As = ({ state, children, className = '' }: { state: string; children: ReactNode; className?: string }) => (
  <figure className={`grid content-start gap-2 ${className}`}>{children}<figcaption className="text-[0.82rem] text-faint">{state}</figcaption></figure>
)
/** Holds a part in a state that normally needs a pointer or the keyboard. */
export const Held = ({ as, children }: { as: 'hover' | 'pressed' | 'focus'; children: ReactNode }) => (
  <span className={{ hover: '[&>*]:brightness-[1.07] [&>*]:border-faint/60', pressed: '[&>*]:scale-[0.965]', focus: '[&>*]:outline-2 [&>*]:outline-offset-3 [&>*]:outline-brand' }[as]}>{children}</span>
)
