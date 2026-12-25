import SIZES from '@/lib/shots.json'

export type ShotName = keyof typeof SIZES

/** Fetches a picture before it is shown, in the size and theme it will have. */
export function soon(name: ShotName) {
  const dark = document.documentElement.dataset.theme === 'dark' ? '-dark' : '', small = SIZES[name][2] && matchMedia('(max-width: 639px)').matches ? '-small' : ''
  new Image().src = `/screens/${name}${dark}${small}.webp`
}

/** A picture of the real app, in the theme around it. Phones get one taken in a narrow window, so its words stay readable. `close` uses that one everywhere. */
export function Shot({ name, alt, className = '', eager, close }: { name: ShotName; alt: string; className?: string; eager?: boolean; close?: boolean }) {
  const [width, height, thin, tall] = SIZES[name]
  return (
    <div className={`overflow-hidden rounded-[18px] border border-line bg-panel shadow-[0_30px_60px_-36px_rgb(26_22_19/0.45)] ${className}`}>
      {['', '-dark'].map(theme => (
        <picture key={theme} className={theme ? 'by-night' : 'by-day'}>
          {thin && !close && <source media="(max-width: 639px)" srcSet={`/screens/${name}${theme}-small.webp`} width={thin} height={tall} />}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`/screens/${name}${theme}${close ? '-small' : ''}.webp`} alt={alt} width={close ? thin : width} height={close ? tall : height} loading={eager ? 'eager' : 'lazy'} decoding="async" className="block h-auto w-full" />
        </picture>
      ))}
    </div>
  )
}
