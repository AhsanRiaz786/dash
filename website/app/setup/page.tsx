import type { Metadata } from 'next'
import { Main, NotOut } from '@/components/Get'
import { PageTop } from '@/components/PageTop'
import { Setup } from '@/components/pages/Setup'
import { End } from '@/components/sections/Close'

export const metadata: Metadata = { title: 'Set up Dash', description: 'From the download to your first answer in a few minutes. No terminal needed.' }

export default function Page() {
  return (
    <>
      <PageTop shape="setup" title="From download to first answer." aside={<NotOut />}>Open the installer, then answer a few short questions. Everything can be left for later.</PageTop>
      <Setup />
      <End title="Set up already?" text="Warm up with a question before your first session."><Main /></End>
    </>
  )
}
