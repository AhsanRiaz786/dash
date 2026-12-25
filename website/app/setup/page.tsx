import type { Metadata } from 'next'
import { GetDash } from '@/components/Get'
import { PageTop } from '@/components/PageTop'
import { Setup } from '@/components/pages/Setup'
import { Close } from '@/components/sections/Close'

export const metadata: Metadata = { title: 'Set up Dash', description: 'From the download to your first answer in five steps. No terminal needed.' }

export default function Page() {
  return (
    <>
      <PageTop title="From download to first answer." aside={<GetDash />}>Five short steps. You need no terminal and no technical knowledge.</PageTop>
      <Setup />
      <Close more={{ label: 'Practise first', href: '/practice/' }} />
    </>
  )
}
