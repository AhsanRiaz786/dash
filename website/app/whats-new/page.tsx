import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Edition, News } from '@/components/pages/News'
import { End } from '@/components/sections/Close'
import { Main } from '@/components/Get'
import { OUT } from '@/lib/release'

export const metadata: Metadata = { title: 'What’s new', description: 'Dash as one small bar, nine AI services to choose from, and a theme of water and glass. See what changed, and what is still missing.' }

export default function Page() {
  return (
    <>
      <PageTop shape="news" mood="success" view="high" title="Dash as one small bar." aside={<Edition />}>{OUT ? 'If you have 1.1.0 or newer, it updates itself.' : 'It is built and tested on Windows, and not out yet.'} These are the big changes.</PageTop>
      <News />
      <End title="Try Practice here." text="One question at a time, with what a strong answer covers."><Main /></End>
    </>
  )
}
