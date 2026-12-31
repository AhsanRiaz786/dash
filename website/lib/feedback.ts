import { usePathname } from 'next/navigation'
import { RELEASE } from '@/lib/release'
import { useSystemName } from '@/lib/system'

const PAGE = process.env.NEXT_PUBLIC_FEEDBACK_PAGE ?? 'https://lab.m-faizananwar.com/feedback'
export type FeedbackKind = 'problem' | 'idea' | 'review'

/** The page learns the version, Mac or Windows, and which page of this site someone came from. Nothing else. */
export function useFeedback() {
  const from = usePathname().replace(/[^a-z0-9-/]/g, '').split('/').filter(Boolean).join('/') || 'home', system = useSystemName()
  return (kind: FeedbackKind) => `${PAGE}?${new URLSearchParams({ product: 'dash', kind, version: `${RELEASE.version} ${system}`.trim(), page: `site/${from}`.slice(0, 40), lang: 'en' })}`
}
