import { Systems } from '@/components/Systems'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'

/** Where one gets the app, on the first page. */
export const GetIt = () => (
  <section id="get" className="band wrap scroll-mt-10">
    <div className="mb-10 flex flex-wrap items-end justify-between gap-x-12 gap-y-6">
      <div><Words>Pick your computer.</Words><Rise className="lead mt-4 max-w-xl">One file, no account. Your computer will ask if you trust it, because we have not paid for a certificate yet.</Rise></div>
      <Rise i={2}><Button href="/download/#ask" next>See what to press</Button></Rise>
    </div>
    <Systems />
  </section>
)
