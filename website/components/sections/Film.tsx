import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { FilmScene } from './FilmScene'

const here = (kind: string) => existsSync(join(process.cwd(), `public/media/product-film.${kind}`))

/**
 * Stands right after the first screen as soon as product-film.mp4 is in public/media. Without a film, nothing here promises one.
 * One setting decides otherwise: NEXT_PUBLIC_FILM=no leaves it out, NEXT_PUBLIC_FILM=yes stops the build when it is missing.
 */
export function Film() {
  const wish = process.env.NEXT_PUBLIC_FILM
  if (wish === 'yes' && !(here('mp4') && here('vtt'))) throw new Error('The film or its captions are missing in public/media.')
  if (wish === 'no' || !here('mp4')) return null
  return <FilmScene words={here('vtt') ? '/media/product-film.vtt' : undefined} />
}
