import { Afterwards } from '@/components/sections/Afterwards'
import { Ask } from '@/components/sections/Ask'
import { Close } from '@/components/sections/Close'
import { Covers } from '@/components/sections/Covers'
import { GetIt } from '@/components/sections/GetIt'
import { Film } from '@/components/sections/Film'
import { Hero } from '@/components/sections/Hero'
import { Price, Right } from '@/components/sections/Honest'
import { Journey } from '@/components/sections/Journey'
import { Proof } from '@/components/sections/Proof'
import { Promise_ } from '@/components/sections/Promise'
import { Steps } from '@/components/sections/Steps'
import { TryIt } from '@/components/sections/TryIt'
import { Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { excerpt } from '@/lib/code'
import { QUESTIONS } from '@/lib/questions'
import { OUT } from '@/lib/release'

const CODE = [excerpt('dash_app/core/keys.py', 'def put(', 14), excerpt('dash_app/engine/prompts.py', '_BASE = ', 13), excerpt('dash_app/engine/download.py', 'def _host(', 11)]
const FIRST = ['When can I download Dash?', 'Can I use Dash in a real interview?', 'What does Dash cost?', 'Does it work without internet?', 'Which apps does it work with?', 'Why does Windows warn me about the installer?']

export default function Home() {
  return (
    <>
      <Hero />
      <Film />
      <TryIt />
      <Promise_ />
      <Covers />
      <Steps />
      <Journey />
      <Afterwards />
      <Proof code={CODE} />
      <Price />
      <Right />
      {OUT && <GetIt />}
      <section className="wrap grid gap-10 border-t border-line pt-[clamp(76px,10vw,148px)] pb-[clamp(76px,10vw,148px)] lg:grid-cols-[0.75fr_1.25fr] lg:gap-16">
        <div><Words className="h-two">Questions people ask.</Words><p className="lead mt-4">Search all of them, or ask the maker.</p><p className="mt-6"><Button href="/questions/" next>See every question</Button></p></div>
        <Ask all={QUESTIONS} first={FIRST} />
      </section>
      <Close />
    </>
  )
}
