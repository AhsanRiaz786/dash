'use client'
import { ChevronDown } from '@/components/icons'
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { isStill, onceSeen } from '@/lib/motion'

type Row = Record<string, string | number>
type Column = { id: string; label: string; right?: boolean; show?: (row: Row) => ReactNode }

/** Sorts by any heading. On a phone the table scrolls inside its own frame. */
export function Table({ columns, rows, label }: { columns: Column[]; rows: Row[]; label: string }) {
  const [by, setBy] = useState<{ id: string; up: boolean }>()
  const sorted = useMemo(() => by ? [...rows].sort((a, b) => (a[by.id] > b[by.id] ? 1 : -1) * (by.up ? 1 : -1)) : rows, [rows, by])
  return (
    <div className="card overflow-x-auto" tabIndex={0} role="region" aria-label={label}>
      <table className="w-full min-w-[520px] border-collapse text-[0.95rem]">
        <thead><tr className="border-b border-line">
          {columns.map(({ id, label, right }) => {
            const now = by?.id === id
            return <th key={id} aria-sort={now ? (by.up ? 'ascending' : 'descending') : 'none'} className={`p-1.5 ${right ? 'text-right' : 'text-left'}`}><button type="button" onClick={() => setBy({ id, up: now ? !by.up : true })} className={`inline-flex h-9 items-center gap-1 rounded-lg px-3 text-[0.86rem] font-[550] transition hover:bg-ink/[0.05] active:scale-95 ${now ? 'text-ink' : 'text-soft'}`}>{label}<ChevronDown size={14} className={`transition-transform duration-300 ease-spring ${now ? (by.up ? 'rotate-180' : '') : 'opacity-30'}`} /></button></th>
          })}
        </tr></thead>
        <tbody>{sorted.map((row, i) => <tr key={String(row[columns[0].id]) + i} className="border-b border-line transition-colors last:border-0 hover:bg-ink/[0.03]">{columns.map(({ id, right, show }) => <td key={id} className={`px-4.5 py-3 ${right ? 'tnum text-right' : ''}`}>{show ? show(row) : row[id]}</td>)}</tr>)}</tbody>
      </table>
    </div>
  )
}

/** Bars grow once, when they are first seen. Point at one, or use Tab, to read it. */
export function Bars({ data, unit = '', label }: { data: { label: string; value: number }[]; unit?: string; label: string }) {
  const ref = useRef<HTMLDivElement>(null), [up, setUp] = useState(true), [at, setAt] = useState(-1), top = Math.max(...data.map(d => d.value))
  useEffect(() => {
    if (isStill() || !ref.current) return
    setUp(false)
    return onceSeen(ref.current, () => setUp(true))
  }, [])
  return (
    <div ref={ref} role="list" aria-label={label} onPointerLeave={() => setAt(-1)} className="flex h-52 items-stretch gap-2">
      {data.map(({ label, value }, i) => (
        <div key={label} role="listitem" tabIndex={0} aria-label={`${label}: ${value}${unit}`} onPointerEnter={() => setAt(i)} onFocus={() => setAt(i)} onBlur={() => setAt(-1)} className="group flex min-w-0 flex-1 flex-col items-center gap-2 rounded-lg">
          <div className="relative w-full flex-1">
            <span className={`tnum absolute left-1/2 z-10 -translate-x-1/2 whitespace-nowrap rounded-lg bg-[#2a2421] px-2 py-1 text-[0.82rem] font-[600] text-white transition-opacity duration-150 ${at === i ? 'opacity-100' : 'opacity-0'}`} style={{ bottom: `calc(${(value / top) * 82}% + 8px)` }}>{value}{unit}</span>
            <span className={`absolute inset-x-0 bottom-0 origin-bottom rounded-t-[9px] rounded-b-[3px] transition-[transform,scale,background-color] duration-500 ease-settle ${at === i ? 'bg-brand' : at < 0 ? 'bg-brand/80' : 'bg-brand/35'}`} style={{ height: `${(value / top) * 82}%`, transform: up ? 'none' : 'scaleY(0)', transitionDelay: up && at < 0 ? `${i * 40}ms` : '0ms' }} />
          </div>
          <span className="max-w-full truncate text-[0.82rem] text-soft">{label}</span>
        </div>
      ))}
    </div>
  )
}

export function Line({ points, label, unit = '' }: { points: { label: string; value: number }[]; label: string; unit?: string }) {
  const [at, setAt] = useState(points.length - 1), low = Math.min(...points.map(p => p.value)), span = Math.max(...points.map(p => p.value)) - low || 1
  const spots = points.map((p, i) => [(i / (points.length - 1)) * 300 + 6, 104 - ((p.value - low) / span) * 84])
  const path = spots.map(([x, y], i) => { if (!i) return `M${x} ${y}`; const [a, b] = spots[i - 1], half = (x - a) / 2; return `C${a + half} ${b} ${x - half} ${y} ${x} ${y}` }).join('')
  const [x, y] = spots[at]
  return (
    <div role="slider" tabIndex={0} aria-label={label} aria-valuemin={0} aria-valuemax={points.length - 1} aria-valuenow={at} aria-valuetext={`${points[at].label}: ${points[at].value}${unit}`} className="touch-pan-y rounded-xl"
      onKeyDown={event => { const by = { ArrowRight: 1, ArrowLeft: -1 }[event.key]; if (by) { event.preventDefault(); setAt(Math.max(0, Math.min(points.length - 1, at + by))) } }}
      onPointerMove={event => { const box = event.currentTarget.getBoundingClientRect(); setAt(Math.max(0, Math.min(points.length - 1, Math.round(((event.clientX - box.left) / box.width) * (points.length - 1))))) }}>
      <p className="tnum mb-2 flex items-baseline gap-2"><span className="font-display text-[1.6rem] font-[600]">{points[at].value}{unit}</span><span className="text-[0.9rem] text-soft">{points[at].label}</span></p>
      <svg viewBox="0 0 312 112" className="w-full overflow-visible" aria-hidden>
        {[20, 62, 104].map(h => <line key={h} x1="6" x2="306" y1={h} y2={h} stroke="var(--line)" strokeDasharray="3 5" />)}
        <path d={`${path}L306 112L6 112Z`} fill="var(--tint)" /><path d={path} fill="none" stroke="var(--brand)" strokeWidth="2.6" strokeLinecap="round" />
        <g style={{ transform: `translate(${x}px, ${y}px)`, transition: 'transform .28s var(--ease-settle)' }}><circle r="9" fill="var(--brand)" opacity=".18" /><circle r="4.5" fill="var(--raised)" stroke="var(--brand)" strokeWidth="2.6" /></g>
      </svg>
    </div>
  )
}
