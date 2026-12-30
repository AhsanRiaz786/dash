import { Ask } from '@/components/sections/Ask'
import { Close } from '@/components/sections/Close'
import { GetIt } from '@/components/sections/GetIt'
import { Dive } from '@/components/sections/Dive'
import { Film } from '@/components/sections/Film'
import { Hero } from '@/components/sections/Hero'
import { Price } from '@/components/sections/Honest'
import { Journey } from '@/components/sections/Journey'
import { Minutes } from '@/components/sections/Minutes'
import { Quiet } from '@/components/sections/Quiet'
import { Story } from '@/components/sections/Story'
import { TryIt } from '@/components/sections/TryIt'
import { Works } from '@/components/sections/Works'
import { Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { QUESTIONS } from '@/lib/questions'
import { OUT } from '@/lib/release'

const FIRST = ['Which apps does it work with?', 'Can Dash take notes of a meeting?', 'What does Dash cost?', 'Can I use Dash in a real interview?', 'Does the answer window cover my call?']

export default function Home() {
  return (
    <>
      <Hero />
      <Story />
      <Works />
      <Film />
      <TryIt />
      <Dive />
      <Minutes />
      <Quiet />
      <Journey />
      <Price />
      {OUT && <GetIt />}
      <section className="wrap grid gap-10 border-t border-line pt-[clamp(76px,10vw,148px)] pb-[clamp(76px,10vw,148px)] lg:grid-cols-[0.75fr_1.25fr] lg:gap-16">
        <div><Words className="h-two">Questions people ask.</Words><p className="mt-6"><Button href="/questions/" next>See every question</Button></p></div>
        <Ask all={QUESTIONS} first={FIRST} />
      </section>
      <Close />
    </>
  )
}
