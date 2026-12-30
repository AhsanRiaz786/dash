import { Puff } from '@/components/Puff'

/** What stands in the film's place until someone presses play. Sizes follow the box, so it never jumps. */
export const Poster = ({ children }: { children?: React.ReactNode }) => (
  <div className="film-poster">
    <span aria-hidden className="film-big" />
    <Puff mood="listening" size={300} className="film-puff" />
    <div className="film-words">
      <p className="font-display font-[600] leading-[1.06] tracking-[-0.01em]">From the question to your own words.</p>
      <span aria-hidden className="film-dash" />
    </div>
    {children}
  </div>
)
