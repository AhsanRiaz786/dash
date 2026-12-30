'use client'
import type { CSSProperties } from 'react'
import { setSound, useSound } from '@/lib/sound'

const SAYS = { on: 'Sounds are on', waits: 'Sounds start when you press', off: 'Sounds are off' }

/** Four small bars. They dance while the sounds are on, rest until the first press, and are crossed out when they are off. */
export function SoundButton({ words = false }: { words?: boolean }) {
  const now = useSound()
  return (
    <button type="button" aria-pressed={now === 'on'} aria-label="Sounds" title={SAYS[now]} data-now={now} data-quiet data-sound onClick={() => setSound(now !== 'on')} className="sound-button press tap">
      <span aria-hidden>{[0.5, 1, 0.68, 0.86].map((tall, i) => <i key={i} style={{ '--tall': tall, '--i': i } as CSSProperties} />)}</span>
      {words && <b>{SAYS[now]}</b>}
    </button>
  )
}
