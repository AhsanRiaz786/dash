import { covered } from './ready'

/** Waits for a moment in which the page is not being scrolled, so that heavy preparation is never felt. Behind the opening screen nothing has to wait. */
let moved = -1e9
if (typeof window !== 'undefined') addEventListener('scroll', () => { moved = performance.now() }, { passive: true })
export async function calm(wait = 160, most = 2500) {
  if (covered()) { await new Promise(done => setTimeout(done)); return }
  const start = performance.now()
  do await new Promise(done => setTimeout(done, 40)); while (performance.now() - moved < wait && performance.now() - start < most)
}
