import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Privacy } from '@/components/pages/Privacy'
import { End } from '@/components/sections/Close'
import { Button } from '@/components/ui/Button'

export const metadata: Metadata = { title: 'Privacy', description: 'What stays on your computer, what goes to your provider, and how to delete all of it.' }

export default function Page() {
  return (
    <>
      <PageTop title="What goes where.">Your voice never leaves your computer. The written question, and the notes that fit it, go to the AI company you pick.</PageTop>
      <Privacy />
      <End title="Something still unclear?" text="Search the questions, or ask a person on GitHub."><Button href="/questions/" kind="main" size="large" next>Search the questions</Button></End>
    </>
  )
}
