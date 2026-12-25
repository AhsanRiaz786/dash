import { FeedbackButton } from '@/components/Feedback'
import { SearchQuestions } from '@/components/Get'
import { Puff } from '@/components/Puff'
import { Button, LinkPill } from '@/components/ui/Button'

export const metadata = { title: 'Page not found' }

export default function NotFound() {
  return (
    <section className="wrap grid min-h-[74vh] content-center justify-items-center pb-20 pt-[140px] text-center">
      <Puff mood="asleep" size={148} className="-ml-6" />
      <h1 className="h-one mt-8 max-w-3xl">Nothing to hear on this page.</h1>
      <p className="lead mt-4 max-w-md">The address may have a typo, or the page has moved.</p>
      <div className="mt-8 flex flex-wrap justify-center gap-3"><Button href="/" kind="main" next>Go to the first page</Button><SearchQuestions /><FeedbackButton kind="problem">Report this problem</FeedbackButton></div>
      <div className="mt-6 flex flex-wrap justify-center gap-2"><LinkPill href="/download/">Get Dash</LinkPill><LinkPill href="/setup/">Set up Dash</LinkPill></div>
    </section>
  )
}
