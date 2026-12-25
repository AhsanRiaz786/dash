'use client'
import { RotateCcw } from '@/components/icons'
import { FeedbackButton } from '@/components/Feedback'
import { Puff } from '@/components/Puff'
import { Button } from '@/components/ui/Button'

export default function Broken({ reset }: { reset: () => void }) {
  return (
    <section className="wrap grid min-h-[74vh] content-center justify-items-center pb-20 pt-[140px] text-center">
      <Puff mood="worried" size={148} className="-ml-6" />
      <h1 className="h-one mt-8 max-w-3xl">This page stopped working.</h1>
      <p className="lead mt-4 max-w-md">Load it again. If that does not help, tell the maker about it.</p>
      <div className="mt-8 flex flex-wrap justify-center gap-3"><Button kind="main" icon={RotateCcw} onClick={reset}>Load it again</Button><FeedbackButton kind="problem">Report this problem</FeedbackButton></div>
    </section>
  )
}
