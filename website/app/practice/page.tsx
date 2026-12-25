import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Practice } from '@/components/pages/Practice'
import { Close } from '@/components/sections/Close'
import { bank } from '@/lib/bank'

export const metadata: Metadata = { title: 'Practice', description: 'Answer real interview questions, check what a strong answer covers, and plan a mock interview for the job you want.' }

export default function Page() {
  return (
    <>
      <PageTop title="Practise before it counts.">Try one of the questions from the app right here. In Dash you answer out loud and get feedback on what you said.</PageTop>
      <Practice bank={bank()} />
      <Close title="Walk in ready." />
    </>
  )
}
