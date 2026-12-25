import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Features } from '@/components/pages/Features'
import { Close } from '@/components/sections/Close'

export const metadata: Metadata = { title: 'What it does', description: 'Live answers, selected text and screenshots, your own documents, and an answer window that never takes the keyboard from you.' }

export default function Page() {
  return (
    <>
      <PageTop title="Everything Dash does.">Four things, done carefully: it listens, it reads, it remembers your notes, and it stays out of the way.</PageTop>
      <Features />
      <Close />
    </>
  )
}
