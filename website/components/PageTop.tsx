import type { CSSProperties, ReactNode } from 'react'
import { Scene } from './Scene'

/** The opening of every page but the first. */
export const PageTop = ({ title, children, aside }: { title: string; children: ReactNode; aside?: ReactNode }) => (
  <section className="on-field page-top relative isolate"><Scene at="top" />
    <div className={`wrap grid pb-10 pt-[136px] sm:pt-[172px] items-end gap-x-12 gap-y-8 ${aside ? 'lg:grid-cols-[1.25fr_auto]' : ''}`}>
      <div>
        <h1 className="h-one max-w-4xl"><span className="line-in"><span>{title}</span></span></h1>
        <div className="lead appear mt-5 max-w-2xl" style={{ '--i': 3 } as CSSProperties}>{children}</div>
      </div>
      {aside && <div className="appear" style={{ '--i': 5 } as CSSProperties}>{aside}</div>}
    </div>
  </section>
)
