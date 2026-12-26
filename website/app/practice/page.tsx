import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Practice } from '@/components/pages/Practice'
import { End } from '@/components/sections/Close'
import { Button } from '@/components/ui/Button'
import { bank } from '@/lib/bank'

export const metadata: Metadata = { title: 'Practice', description: 'Answer real interview questions, check what a strong answer covers, and plan a mock interview for the job you want.' }

export default function Page() {
  return (
    <>
      <PageTop mood="listening" view="half" title="Practise before it counts.">Try one of the questions from the app right here. In Dash you answer out loud and get feedback on what you said.</PageTop>
      <Practice bank={bank()} />
      <End title="Want feedback on your voice?" text="In the app, Dash listens to your answer and tells you what to change."><Button href="/download/" kind="main" size="large" next>See when you can get it</Button><Button href="/features/" size="large" next>See what else it does</Button></End>
    </>
  )
}
