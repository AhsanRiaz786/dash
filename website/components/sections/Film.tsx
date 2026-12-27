import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { Player } from '@/components/product/Player'
import { Poster } from '@/components/product/Poster'
import { Rise, Words } from '@/components/Rise'

const here = (kind: string) => existsSync(join(process.cwd(), `public/media/product-film.${kind}`))

/**
 * Stands right after the first screen as soon as product-film.mp4 is in public/media. Without a film, nothing here promises one.
 * One setting decides otherwise: NEXT_PUBLIC_FILM=no leaves it out, NEXT_PUBLIC_FILM=yes stops the build when it is missing.
 */
export function Film() {
  const wish = process.env.NEXT_PUBLIC_FILM
  if (wish === 'yes' && !(here('mp4') && here('vtt'))) throw new Error('The film or its captions are missing in public/media.')
  if (wish === 'no' || !here('mp4')) return null
  return (
    <section id="film" className="wide pt-[clamp(72px,9vw,130px)] text-center">
      <Words className="h-two">Say um here first.</Words>
      <Rise className="lead mx-auto mt-3 max-w-xl">The night before an interview, as a short film.</Rise>
      <Rise className="film-stage mt-8 sm:mt-10">
        <Player src="/media/product-film.mp4" words={here('vtt') ? '/media/product-film.vtt' : undefined}>
          {here('jpg') ? <img src="/media/product-film.jpg" alt="" loading="lazy" decoding="async" className="film-still" /> : <Poster />}
        </Player>
      </Rise>
    </section>
  )
}
