import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Bank } from '@/components/pages/Practice'

/** The app and the website share one list of practice questions. */
export const bank = (): Bank => Object.entries(JSON.parse(readFileSync(join(process.cwd(), '../dash_app/assets/practice.json'), 'utf8')) as Record<string, Bank[0]['questions']>).map(([topic, questions]) => ({ topic, questions }))
