import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Privacy } from '@/components/pages/Privacy'
import { Close } from '@/components/sections/Close'

export const metadata: Metadata = { title: 'Privacy', description: 'What stays on your computer, what goes to your provider, and how to delete all of it.' }

export default function Page() {
  return (
    <>
      <PageTop title="What goes where.">Your sound stays on your computer. Here is everything else, piece by piece, with nothing left out.</PageTop>
      <Privacy />
      <Close />
    </>
  )
}
