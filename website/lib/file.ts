let last = 0

/** Hands the visitor a file made on this page. The second half of a double press gives false. */
export function saveFile(name: string, text: string, type: string) {
  if (Date.now() - last < 900) return false
  last = Date.now()
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([text], { type }))
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  return true
}
