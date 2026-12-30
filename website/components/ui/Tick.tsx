/** Done. A small seal with a soft edge pops up and the tick draws itself on it. Without the seal it is only the tick. */
export const Tick = ({ size = 20, seal = true, className = '' }: { size?: number; seal?: boolean; className?: string }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden className={`tick-seal shrink-0 ${className}`}>
    {seal && <path className="tick-ground" fill="var(--tick, var(--brand))" d="M12.00 2.40A3.35 3.35 0 0 1 17.64 4.23A3.35 3.35 0 0 1 21.13 9.03A3.35 3.35 0 0 1 21.13 14.97A3.35 3.35 0 0 1 17.64 19.77A3.35 3.35 0 0 1 12.00 21.60A3.35 3.35 0 0 1 6.36 19.77A3.35 3.35 0 0 1 2.87 14.97A3.35 3.35 0 0 1 2.87 9.03A3.35 3.35 0 0 1 6.36 4.23A3.35 3.35 0 0 1 12.00 2.40Z" />}
    <path className="tick-line" pathLength={1} stroke={seal ? 'var(--tick-ink, var(--over))' : 'currentColor'} strokeWidth={seal ? 2.3 : 3} strokeLinecap="round" strokeLinejoin="round" d="M7.6 12.4l3.1 3 5.8-6.2" />
  </svg>
)
