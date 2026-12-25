'use client'
import { useEffect, useRef, useState } from 'react'
import { isStill, onceSeen } from '@/lib/motion'

/** A number whose digits roll into place the first time it is seen. */
export function Roll({ value, className = '' }: { value: number; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null)
  const [there, setThere] = useState(true)
  useEffect(() => {
    if (!ref.current || isStill()) return
    if (ref.current.getBoundingClientRect().top < innerHeight) return
    setThere(false)
    return onceSeen(ref.current, () => setThere(true))
  }, [])
  const digits = String(value).split('')
  return (
    <span ref={ref} className={`tnum inline-flex ${className}`}>
      <span className="sr-only">{value}</span>
      {digits.map((digit, i) => (
        <span key={i} aria-hidden className="inline-block h-[1em] overflow-clip leading-none">
          <span className="block" style={{ transform: `translateY(${there ? -Number(digit) * 10 : 0}%)`, transition: `transform ${0.5 + i * 0.09}s var(--ease-settle)` }}>
            {'0123456789'.split('').map(d => <span key={d} className="block h-[1em] leading-none">{d}</span>)}
          </span>
        </span>
      ))}
    </span>
  )
}
