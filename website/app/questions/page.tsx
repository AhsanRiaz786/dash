import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Ask } from '@/components/sections/Ask'
import { Close } from '@/components/sections/Close'
import { QUESTIONS } from '@/lib/questions'

export const metadata: Metadata = { title: 'Questions', description: 'What Dash costs, what it sends, when you may use it, and what to do when something does not work.' }

export default function Page() {
  return (
    <>
      <PageTop title="Good questions, straight answers.">Search them all, or ask a person if yours is missing.</PageTop>
      <section className="wrap max-w-[1000px] pb-[clamp(76px,10vw,148px)]"><Ask all={QUESTIONS} /></section>
      <Close />
    </>
  )
}
