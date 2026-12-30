import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Ask } from '@/components/sections/Ask'
import { End } from '@/components/sections/Close'
import { Button } from '@/components/ui/Button'
import { QUESTIONS } from '@/lib/questions'

export const metadata: Metadata = { title: 'Questions', description: 'What Dash costs, what it sends, when you may use it, and what to do when something does not work.' }

export default function Page() {
  return (
    <>
      <PageTop shape="questions" mood="thinking" title="Good questions, straight answers.">Search them all, or ask the maker if yours is missing.</PageTop>
      <section className="wrap pb-[clamp(76px,10vw,148px)]"><Ask all={QUESTIONS} /></section>
      <End title="Rather see it than read it?" text="Play a question to Dash on the first page and watch the answer arrive."><Button href="/#try" kind="main" size="large" next>Ask it something</Button><Button href="/setup/" size="large" next>See the setup</Button></End>
    </>
  )
}
