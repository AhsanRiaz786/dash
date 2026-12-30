import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Features } from '@/components/pages/Features'
import { End } from '@/components/sections/Close'
import { Main, Second } from '@/components/Get'

export const metadata: Metadata = { title: 'What it does', description: 'Live answers, selected text and screenshots, your own documents, and an answer window that never takes the keyboard from you.' }

export default function Page() {
  return (
    <>
      <PageTop shape="features" view="high" title="Everything Dash does.">It listens, it reads, it remembers your notes, and it stays out of the way.</PageTop>
      <Features />
      <End title="Now try it on a real question." text="64 of them are here, for any job and for programming."><Main /><Second /></End>
    </>
  )
}
