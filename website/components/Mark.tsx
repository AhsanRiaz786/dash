/** The logo: a dash that opens into a voice and closes again. */
export const Mark = ({ size = 28, className = '' }: { size?: number; className?: string }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden className={`mark ${className}`}>
    {[[0.6, 4.6, 3], [6.5, 3, 9], [10.5, 3, 17], [14.5, 3, 9], [18.8, 4.6, 3]].map(([x, wide, tall], i) => (
      <rect key={x} x={x} y={12 - tall / 2} width={wide} height={tall} rx="1.5" fill={i === 2 ? 'var(--warm)' : 'currentColor'} style={{ transformOrigin: '12px 12px', transitionDelay: `${i * 30}ms` }} />
    ))}
  </svg>
)
