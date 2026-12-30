import type { CSSProperties } from 'react'

/**
 * Words whose letters roll over, one after the other, when the thing around them is pointed at.
 * The letters are drawn by the style sheet, so the words stand in the page only once.
 */
export const Letters = ({ children }: { children: string }) => (
  <span className="rolls">
    <span className="sr-only">{children}</span>
    <span aria-hidden>{[...children].map((letter, i) => <i key={i} data-l={letter} style={{ '--i': i } as CSSProperties} />)}</span>
  </span>
)
