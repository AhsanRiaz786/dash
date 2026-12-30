'use client'

// What the first page needs before it is shown. Every part says when it is ready, and the opening screen waits for all of them.
let all = 0, done = 0, open = false
const heard = new Set<() => void>(), tell = () => heard.forEach(one => one())

/** Whether the opening screen still covers the page. Whatever is heavy is best done now. */
export const covered = () => !open && typeof document !== 'undefined' && !!document.getElementById('opening')
export const isOpen = () => open
/** One more thing to wait for. Call what comes back when it is there, or when it will not come. No part is waited for longer than `most`. */
export function need(most = 12000) {
  if (!covered()) return () => {}
  let left = true
  const end = () => { if (!left) return; left = false; clearTimeout(timer); done++; tell() }, timer = window.setTimeout(end, most)
  all++; tell()
  return end
}
export const howFar = () => (all ? done / all : 0)
export const onReady = (listen: () => void) => { heard.add(listen); return () => { heard.delete(listen) } }
export function setOpen() { open = true; tell() }
/** When the page can be seen: at once, or after the opening screen. */
export const whenOpen = () => new Promise<void>(go => { if (!covered()) return go(); const off = onReady(() => { if (open) { off(); go() } }) })
