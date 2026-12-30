import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Practice } from '@/components/pages/Practice'
import { End } from '@/components/sections/Close'
import { Button } from '@/components/ui/Button'
import { bank } from '@/lib/bank'
import { OUT } from '@/lib/release'

export const metadata: Metadata = { title: 'Practice', description: 'Answer real interview questions, check what a strong answer covers, and plan a mock interview for the job you want.' }

export default function Page() {
  return (
    <>
      <PageTop shape="practice" mood="listening" view="half" title="Practise before it counts.">Try a question right here.</PageTop>
      <Practice bank={bank()} />
      <End title="Want feedback on your voice?" text="The app listens and tells you what to change."><Button href="/download/" kind="main" size="large" next>{OUT ? 'Get Dash' : 'See when you can get it'}</Button><Button href="/features/" size="large" next>See what else it does</Button></End>
    </>
  )
}
