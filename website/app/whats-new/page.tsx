import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Edition, News } from '@/components/pages/News'
import { Close } from '@/components/sections/Close'

export const metadata: Metadata = { title: "What's new", description: 'Dash is now an app you download and open. See what changed, and what is still missing.' }

export default function Page() {
  return (
    <>
      <PageTop title="Dash is an app now." aside={<Edition />}>It used to take nine lines in a terminal. Drag the handle to see the difference.</PageTop>
      <News />
      <Close />
    </>
  )
}
