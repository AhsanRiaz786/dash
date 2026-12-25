import { say } from '@/components/ui/Over'

const two = (n: number) => String(n).padStart(2, '0')
const stamp = (d: Date) => `${d.getFullYear()}${two(d.getMonth() + 1)}${two(d.getDate())}T${two(d.getHours())}${two(d.getMinutes())}00`

/** The same moment everywhere, as calendars want it for the day an entry was made. */
const zulu = (d: Date) => `${d.toISOString().slice(0, 19).replace(/[-:]/g, '')}Z`

/** Saves one calendar entry as a file that every calendar can open. */
export function saveEvent({ file, title, about, from, minutes }: { file: string; title: string; about: string; from: Date; minutes: number }) {
  const text = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Dash//Website//EN', 'BEGIN:VEVENT', `UID:${stamp(from)}-${file}@dash`, `DTSTAMP:${zulu(new Date())}`, `DTSTART:${stamp(from)}`, `DTEND:${stamp(new Date(from.getTime() + minutes * 60_000))}`, `SUMMARY:${title}`, `DESCRIPTION:${about}`, 'BEGIN:VALARM', 'TRIGGER:-PT15M', 'ACTION:DISPLAY', `DESCRIPTION:${title}`, 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR', ''].join('\r\n')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([text], { type: 'text/calendar' }))
  link.download = `${file}.ics`
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  say('Saved. Open the file to add it to your calendar.', 'good')
}
