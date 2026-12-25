'use client'
import { FileCheck2, FileText, FileX2, Trash2, Upload } from '@/components/icons'
import { useId, useRef, useState } from 'react'
import { IconButton } from './Button'

export type Dropped = { name: string; size: number; state: 'reading' | 'ready' | 'refused'; why?: string }
const size = (bytes: number) => (bytes > 1e6 ? `${(bytes / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1000))} KB`)

/** Files stay in the browser. The page only looks at the name and the size. */
export function FileDrop({ kinds, limit = 25, files, onFiles }: { kinds: string[]; limit?: number; files: Dropped[]; onFiles: (next: (now: Dropped[]) => Dropped[]) => void }) {
  const [over, setOver] = useState(false), input = useRef<HTMLInputElement>(null), id = useId()
  const take = (list: FileList | null) => {
    if (!list?.length) return
    const fresh = [...list].map((file): Dropped => {
      const kind = file.name.split('.').pop()!.toLowerCase()
      const why = !kinds.includes(kind) ? `Dash can't read .${kind} files.` : file.size > limit * 1e6 ? `Larger than ${limit} MB.` : undefined
      return { name: file.name, size: file.size, state: why ? 'refused' : 'reading', why }
    })
    onFiles(now => [...now.filter(old => !fresh.some(f => f.name === old.name)), ...fresh])
    setTimeout(() => onFiles(now => now.map(file => (file.state === 'reading' ? { ...file, state: 'ready' } : file))), 900)
  }
  return (
    <div>
      <label htmlFor={id} onDragOver={event => { event.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={event => { event.preventDefault(); setOver(false); take(event.dataTransfer.files) }}
        className={`grid justify-items-center gap-1.5 rounded-[18px] border-2 border-dashed px-6 py-9 text-center transition-[border-color,background-color,transform] duration-200 focus-within:border-brand ${over ? 'scale-[1.01] border-brand bg-tint' : 'border-line bg-panel hover:border-faint/60'}`}>
        <span className={`mb-1 grid size-11 place-items-center rounded-[13px] bg-brand/14 text-brand transition-transform duration-300 ease-spring ${over ? '-translate-y-1 scale-110' : ''}`}><Upload size={20} /></span>
        <span className="font-[600]">{over ? 'Let go to add it' : 'Drop a file here, or choose one'}</span>
        <span className="text-[0.9rem] text-soft">{kinds.map(k => k.toUpperCase()).join(', ')}, up to {limit} MB</span>
        <input ref={input} id={id} type="file" multiple accept={kinds.map(k => `.${k}`).join(',')} onChange={event => { take(event.target.files); event.target.value = '' }} className="sr-only" />
      </label>
      {files.length > 0 && (
        <ul className="mt-3 grid gap-2">
          {files.map(file => {
            const Icon = file.state === 'ready' ? FileCheck2 : file.state === 'refused' ? FileX2 : FileText
            return (
              <li key={file.name} className="appear flex items-center gap-3 rounded-[14px] border border-line bg-panel py-2 pl-3.5 pr-2">
                <Icon size={19} className={`shrink-0 ${file.state === 'ready' ? 'text-good' : file.state === 'refused' ? 'text-bad' : 'text-faint'}`} />
                <span className="min-w-0 flex-1"><span className="block truncate text-[0.95rem] font-[550]">{file.name}</span><span className={`block text-[0.84rem] ${file.state === 'refused' ? 'text-bad' : file.state === 'reading' ? 'shimmer' : 'text-soft'}`}>{file.why ?? (file.state === 'reading' ? 'Reading it' : `${size(file.size)}, ready`)}</span></span>
                <IconButton icon={Trash2} label={`Remove ${file.name}`} size={36} onClick={() => { input.current?.focus({ preventScroll: true }); onFiles(now => now.filter(old => old.name !== file.name)) }} />
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
