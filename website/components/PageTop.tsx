import type { CSSProperties, ReactNode } from 'react'
import type { Mood } from './Puff'
import { Scene, type View } from './Scene'

/** The opening of every page but the first. */
export const PageTop = ({ title, children, aside, view = 'low', mood }: { title: string; children: ReactNode; aside?: ReactNode; view?: View; mood?: Mood }) => (
  <section className="on-field page-top relative isolate"><Scene at={view} mood={mood} />
    <div className="wrap pb-10 pt-[136px] sm:pt-[172px]">
      <h1 className="h-one max-w-4xl"><span className="line-in"><span>{title}</span></span></h1>
      <div className="lead appear mt-5 max-w-2xl" style={{ '--i': 3 } as CSSProperties}>{children}</div>
      {aside && <div className="appear mt-6" style={{ '--i': 5 } as CSSProperties}>{aside}</div>}
    </div>
  </section>
)
