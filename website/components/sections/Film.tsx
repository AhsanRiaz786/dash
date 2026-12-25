import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { Player } from '@/components/product/Player'
import { Poster } from '@/components/product/Poster'
import { Rise, Words } from '@/components/Rise'

const here = (file: string) => existsSync(join(process.cwd(), 'public/media', file))

/** Plays the film once it is in public/media. Until then the same poster stands in the same place. */
export function Film() {
  return (
    <section className="wrap pt-[clamp(72px,9vw,130px)]">
      <Words className="h-two">See it from start to finish.</Words>
      <Rise className="mt-8">
        {here('product-film.mp4')
          ? <Player src="/media/product-film.mp4" words={here('product-film.vtt') ? '/media/product-film.vtt' : undefined}><Poster /></Player>
          : <div className="film-box"><Poster /></div>}
      </Rise>
    </section>
  )
}
