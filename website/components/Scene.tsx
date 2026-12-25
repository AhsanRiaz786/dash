import type { CSSProperties } from 'react'
import { Puff } from './Puff'

/** Where the sun of a page stands: in the lower or the upper corner, or half risen. */
export type View = 'low' | 'high' | 'half'

/** The coloured field of a bold theme: one large sun cut by an edge, and one small dot. Other themes don't show it; the soft one seats the puff on it. */
export const Scene = ({ at }: { at: 'first' | View | 'end' }) => (
  <div aria-hidden className={`scene scene-${at}`}>
    <i data-depth className="sun" style={{ '--depth': 0.12, '--reach': -10 } as CSSProperties} /><i data-depth className="spot" style={{ '--depth': -0.05, '--reach': 14 } as CSSProperties} />
    {at !== 'first' && at !== 'end' && <Puff mood="idle" size={172} className="scene-puff" />}
  </div>
)
