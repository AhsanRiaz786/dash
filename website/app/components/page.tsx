import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Inputs } from '@/components/states/Inputs'
import { Views } from '@/components/states/Views'
import { LinkPill } from '@/components/ui/Button'

export const metadata: Metadata = { title: 'Every part, in every state', robots: { index: false } }

export default function Page() {
  return (
    <>
      <PageTop title="Every part, in every state.">What this site is built from: at rest, pointed at, pressed, busy, empty, wrong and done.</PageTop>
      <div className="wrap pb-24">
        <nav aria-label="Groups" className="mb-10 flex flex-wrap gap-2">{[['buttons', 'Buttons'], ['fields', 'Fields'], ['choices', 'Choices'], ['over', 'Above the page'], ['cards', 'Cards and lists'], ['data', 'Data'], ['lights', 'Lights'], ['app', 'App pieces']].map(([id, label]) => <LinkPill key={id} href={`#${id}`}>{label}</LinkPill>)}</nav>
        <Inputs />
        <Views />
      </div>
    </>
  )
}
