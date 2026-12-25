/** Close pictures of one part. On a phone they take the place of the whole window, which would be too small to read. */
const CLOSE: Record<string, [number, number]> = { 'step-key': [950, 920], 'step-sound': [950, 540], 'step-notes': [950, 970], 'step-try': [950, 770] }

/** A picture of the real app. The frame keeps its shape before the picture arrives. */
export function Shot({ name, alt, className = '', eager, close }: { name: string; alt: string; className?: string; eager?: boolean; close?: boolean }) {
  const [width, height] = CLOSE[name] ?? [760, 620], part = `/screens/${name}-close.webp`
  return (
    <div className={`overflow-hidden rounded-[18px] border border-line bg-panel shadow-[0_30px_60px_-36px_rgb(26_22_19/0.45)] ${className}`}>
      <picture>
        {!close && <source media="(max-width: 639px)" srcSet={part} width={width} height={height} />}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={close ? part : `/screens/${name}.webp`} alt={alt} width={close ? width : 1640} height={close ? height : 1140} loading={eager ? 'eager' : 'lazy'} decoding="async" className="block h-auto w-full" />
      </picture>
    </div>
  )
}
