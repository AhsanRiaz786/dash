import SIZES from '@/lib/shots.json'

export type ShotName = keyof typeof SIZES
/** The app is photographed in each of its themes. Without a name it is the light one. */
const LOOKS = ['dark', 'signature', 'cute', 'festive'] as const

/** Fetches a picture before it is shown, in the size and theme it will have. */
export function soon(name: ShotName) {
  const theme = document.documentElement.dataset.theme ?? '', look = (LOOKS as readonly string[]).includes(theme) ? `-${theme}` : '', small = SIZES[name][2] && matchMedia('(max-width: 639px)').matches ? '-small' : ''
  new Image().src = `/screens/${name}${look}${small}.webp`
}

/** A picture of the real app, in the theme around it. Phones get one taken in a narrow window, so its words stay readable. `close` uses that one everywhere. */
export function Shot({ name, alt, className = '', eager, close }: { name: ShotName; alt: string; className?: string; eager?: boolean; close?: boolean }) {
  const [width, height, thin, tall] = SIZES[name]
  return (
    <div className={`overflow-hidden rounded-[18px] border border-line bg-panel shadow-[0_30px_60px_-36px_rgb(26_22_19/0.45)] ${className}`}>
      {['', ...LOOKS].map(look => [look && `-${look}`, `by-${look || 'light'}`]).map(([theme, by]) => (
        <picture key={theme} className={`shot ${by}`}>
          {thin && !close && <source media="(max-width: 639px)" srcSet={`/screens/${name}${theme}-small.webp`} width={thin} height={tall} />}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`/screens/${name}${theme}${close ? '-small' : ''}.webp`} alt={alt} width={close ? thin : width} height={close ? tall : height} loading={eager ? 'eager' : 'lazy'} decoding="async" className="block h-auto w-full" />
        </picture>
      ))}
    </div>
  )
}
