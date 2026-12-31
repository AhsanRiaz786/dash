import installer from './installer.json'
import { OUT, SYSTEMS } from '@/lib/release'

// The few facts and addresses the whole site shares.
export const REPO = 'https://github.com/m-faizananwar/dash'
/** The code of exactly the version that can be downloaded. */
export const CODE = `${REPO}/tree/v${installer.version}`
export const AUTHOR = { name: 'Muhammad Faizan Anwar', url: 'https://github.com/m-faizananwar' }
export const SITE = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3300'
export const source = (path: string) => `${REPO}/blob/v${installer.version}/${path}`

export const PROVIDERS = [
  { name: 'Groq', url: 'https://console.groq.com/keys', line: 'The fastest to answer.' },
  { name: 'Google Gemini', url: 'https://aistudio.google.com/apikey', line: 'Strong with pictures.' },
  { name: 'Ollama', url: 'https://ollama.com/download', line: 'Runs on your own computer.' },
  { name: 'OpenAI', url: 'https://platform.openai.com/api-keys', line: 'Pay as you go.' },
  { name: 'Claude', url: 'https://platform.claude.com/keys/api-keys', line: 'Pay as you go.' },
] as const

export type NavItem = { href: string; title: string; line: string; icon: string }
export const NAV: { title: string; href: string; items?: NavItem[] }[] = [
  {
    title: 'What it does', href: '/features/',
    items: [
      { href: '/features/#live', title: 'Live answers', line: 'Hears a question, shows an answer.', icon: 'AudioLines' },
      { href: '/features/#anywhere', title: 'From any app', line: 'Ask about selected text or the screen.', icon: 'Crop' },
      { href: '/features/#documents', title: 'Your documents', line: 'Answers built on your own notes.', icon: 'FileText' },
      { href: '/practice/', title: 'Practice', line: 'Mock interviews with feedback.', icon: 'MessagesSquare' },
    ],
  },
  { title: 'Practice', href: '/practice/' },
  { title: 'Privacy', href: '/privacy/' },
  {
    title: 'Help', href: '/setup/',
    items: [
      { href: '/download/', title: 'Get Dash', line: OUT ? `For ${SYSTEMS}.` : 'Not out yet. See how to be told.', icon: 'Download' },
      { href: '/setup/', title: 'Set up Dash', line: 'From download to first answer.', icon: 'ListChecks' },
      { href: '/questions/', title: 'Questions', line: 'Search, or ask a person.', icon: 'CircleHelp' },
      { href: '/whats-new/', title: 'What’s new', line: 'Every change, in plain words.', icon: 'Sparkle' },
    ],
  },
]
