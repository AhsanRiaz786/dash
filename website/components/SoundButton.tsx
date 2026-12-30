'use client'
import type { CSSProperties } from 'react'
import { setSound, useSound } from '@/lib/sound'

/** Four small bars. They dance while the sounds are on, and lie flat while they are off. */
export function SoundButton({ words = false }: { words?: boolean }) {
  const on = useSound()
  return (
    <button type="button" aria-pressed={on} aria-label="Sounds" title={on ? 'Sounds are on' : 'Sounds are off'} data-on={on} data-quiet onClick={() => setSound(!on)} className="sound-button press tap">
      <span aria-hidden>{[0.5, 1, 0.68, 0.86].map((tall, i) => <i key={i} style={{ '--tall': tall, '--i': i } as CSSProperties} />)}</span>
      {words && <b>{on ? 'Sounds are on' : 'Sounds are off'}</b>}
    </button>
  )
}
