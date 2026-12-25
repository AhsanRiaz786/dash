const TALL = [18, 34, 58, 40, 76, 52, 92, 66, 38, 84, 58, 30, 62, 96, 70, 44, 80, 50, 28, 60, 42, 72, 36, 20]

/** Bars of sound. They only move while something is being heard. */
export const Wave = ({ on, className = '' }: { on: boolean; className?: string }) => (
  <div aria-hidden className={`flex items-center gap-[5px] ${className}`}>
    {TALL.map((tall, i) => <span key={i} className="flex-1 rounded-full bg-warm transition-[transform,scale,opacity] duration-300 ease-settle" style={{ height: '100%', transform: `scaleY(${on ? tall / 100 : 0.07})`, opacity: on ? 1 : 0.55, animation: on ? `wave ${0.5 + (i % 5) * 0.09}s ${(i % 7) * -0.11}s ease-in-out infinite alternate` : undefined, '--tall': tall / 100 } as React.CSSProperties} />)}
  </div>
)
