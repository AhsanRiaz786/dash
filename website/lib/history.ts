// A made-up day of using Dash, in the shape the app keeps it.
export type Entry = { id: number; time: string; source: 'heard' | 'practice' | 'region' | 'typed'; ask: string; answer: string; star?: boolean }
/** What the app calls each way of asking, on the page and in the table. */
export const KINDS: Record<Entry['source'], string> = { heard: 'Heard', practice: 'Practice', region: 'Screen', typed: 'Typed' }
export const DAY: Entry[] = [
  { id: 1, time: '16:42', source: 'heard', ask: 'Why did the opening move to Thursday?', answer: 'The new sign arrives on Wednesday. Thursday gives us one full day to put it up. The rest of the plan is unchanged.', star: true },
  { id: 2, time: '15:10', source: 'practice', ask: 'Tell me about a time you changed your mind.', answer: '**Worked:** you named the exact moment.\n\n**Change:** say what you did in the first week after.' },
  { id: 3, time: '14:55', source: 'heard', ask: 'Can we start a week earlier?', answer: 'Only the first part. The printer needs the files by Friday, so the rest stays on the 28th.', star: true },
  { id: 4, time: '11:28', source: 'region', ask: 'A part of the screen', answer: '**What it shows:** more people opened the newsletter in March, and fewer clicked.\n\n**Worth saying:** the first link moves to the top in April.' },
  { id: 5, time: '10:04', source: 'typed', ask: 'What did Mia promise last week?', answer: 'The new plan for print and online ads, by Friday.' },
]
/** A table has no bold, so the marks for it stay out. */
const plain = (text: string) => text.replaceAll('**', '')
export const csv = (entries: Entry[]) => '\uFEFF' + [['When', 'How it was asked', 'Question', 'Answer', 'Provider'], ...entries.map(e => [`2026-01-12 ${e.time}`, KINDS[e.source], e.ask, plain(e.answer), 'example'])].map(row => row.map(cell => `"${cell.replaceAll('"', '""')}"`).join(',')).join('\r\n')
