'use client'
import { useEffect, useId, useState, type ReactNode } from 'react'
import { ChevronDown } from '@/components/icons'

/** Opens the fold with this id from anywhere on the page. */
export const unfold = (id: string) => dispatchEvent(new CustomEvent('unfold', { detail: id }))

/** A title that opens and closes what is under it. Both ways are one movement. */
export function Fold({ id, title, children }: { id: string; title: ReactNode; children: ReactNode }) {
  const [open, setOpen] = useState(false), body = useId()
  useEffect(() => {
    const look = () => { if (location.hash === `#${id}`) setOpen(true) }, called = (event: Event) => { if ((event as CustomEvent).detail === id) setOpen(true) }
    look()
    addEventListener('hashchange', look); addEventListener('unfold', called)
    return () => { removeEventListener('hashchange', look); removeEventListener('unfold', called) }
  }, [id])
  return (
    <div id={id} data-open={open} className="fold scroll-mt-28">
      <button type="button" aria-expanded={open} aria-controls={body} onClick={() => setOpen(!open)} className="group flex w-full items-center gap-3 rounded-[inherit] p-6 text-left font-[600] sm:p-7">
        {title}<ChevronDown size={18} className={`ml-auto shrink-0 text-faint transition-transform duration-500 ease-spring ${open ? 'rotate-180' : ''}`} />
      </button>
      <div id={body} inert={!open} data-fold className="fold-body"><div><div className="fold-in px-6 pb-6 sm:px-7 sm:pb-7">{children}</div></div></div>
    </div>
  )
}
