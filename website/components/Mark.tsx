import { MIDDLE, OUTER, PLAIN, SIDES } from './puff-shapes'

/** The logo: the puff at rest. */
export const Mark = ({ size = 36, className = '' }: { size?: number; className?: string }) => (
  <svg width={size} height={size} viewBox="0 0 256 256" aria-hidden className={`mark shrink-0 ${className}`}>
    <path d={MIDDLE + SIDES} fill="#ff6a2b" className="mark-trail" />
    <path d={OUTER} fill="#ff6a2b" />
    <path d={PLAIN} fill="#fff5ec" />
    {[135, 191].map(x => <g key={x}><ellipse cx={x} cy="131" rx="13.5" ry="18" fill="#2b130a" /><circle cx={x + 3.8} cy="125.4" r="4.3" fill="#fff" /></g>)}
    <path d="M150 151q13 15 26 0" fill="none" stroke="#2b130a" strokeWidth="7.5" strokeLinecap="round" />
  </svg>
)
