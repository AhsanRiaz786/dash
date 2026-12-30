import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Edition, News } from '@/components/pages/News'
import { End } from '@/components/sections/Close'
import { Main } from '@/components/Get'
import { OUT } from '@/lib/release'

export const metadata: Metadata = { title: 'What’s new', description: 'Speak into any app, throw the tag, and choose who turns speech into text. See what changed, and what is still missing.' }

export default function Page() {
  return (
    <>
      <PageTop shape="news" mood="success" view="high" title="Speak, and Dash types it." aside={<Edition />}>{OUT ? 'If you have 1.1.0, it updates itself.' : 'It is built and tested on Windows, and not out yet.'} These are the four big changes.</PageTop>
      <News />
      <End title="Try the new Practice here." text="One question at a time, with what a strong answer covers."><Main /></End>
    </>
  )
}
