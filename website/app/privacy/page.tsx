import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Privacy } from '@/components/pages/Privacy'
import { End } from '@/components/sections/Close'
import { Button } from '@/components/ui/Button'

export const metadata: Metadata = { title: 'Privacy', description: 'What stays on your computer, what goes to your provider, and how to delete all of it.' }

export default function Page() {
  return (
    <>
      <PageTop shape="privacy" mood="asleep" title="What goes where.">Your voice stays on your computer, unless you choose a speech service. The question, with the notes that fit, goes to the AI you chose. Pictures and the text of a meeting go only if you allow it.</PageTop>
      <Privacy />
      <End title="Something still unclear?" text="Search the questions, or ask the maker."><Button href="/questions/" kind="main" size="large" next>Search the questions</Button></End>
    </>
  )
}
