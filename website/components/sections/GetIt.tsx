import { Systems } from '@/components/Systems'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'

/** Where one gets the app, on the first page. */
export const GetIt = () => (
  <section id="get" className="band wrap scroll-mt-10">
    <div className="mb-10 flex flex-wrap items-end justify-between gap-x-12 gap-y-6">
      <div><Words>Free. Pick your computer.</Words><Rise className="lead mt-4 max-w-xl">No account, no trial and no paid version. Answers use a free Groq or Gemini plan, your own account elsewhere, or Ollama on your own computer.</Rise></div>
      <Rise i={2}><Button href="/download/#ask" next>See what to press</Button></Rise>
    </div>
    <Systems />
  </section>
)
