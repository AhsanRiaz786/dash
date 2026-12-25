import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { Player } from '@/components/product/Player'
import { Rise, Words } from '@/components/Rise'

const here = (file: string) => existsSync(join(process.cwd(), 'public/media', file))

/** Shows up only when the film is in public/media. Without it, the page has no gap. */
export function Film() {
  if (!here('product-film.mp4')) return null
  return (
    <section className="wrap pt-[clamp(72px,9vw,130px)]">
      <Words className="h-two">See it from start to finish.</Words>
      <Rise className="mt-8"><Player src="/media/product-film.mp4" poster={here('product-film-poster.jpg') ? '/media/product-film-poster.jpg' : undefined} words={here('product-film.vtt') ? '/media/product-film.vtt' : undefined} /></Rise>
    </section>
  )
}
