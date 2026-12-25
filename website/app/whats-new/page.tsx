import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Edition, News } from '@/components/pages/News'
import { End } from '@/components/sections/Close'
import { Main } from '@/components/Get'

export const metadata: Metadata = { title: 'What’s new', description: 'Dash is now an app you download and open. See what changed, and what is still missing.' }

export default function Page() {
  return (
    <>
      <PageTop title="Dash is an app now." aside={<Edition />}>You download it, open it, and it shows you the rest. These are the four big changes.</PageTop>
      <News />
      <End title="Try the new Practice here." text="One question at a time, with what a strong answer covers."><Main /></End>
    </>
  )
}
