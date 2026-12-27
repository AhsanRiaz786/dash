'use client'
import { Bell, CalendarPlus, Check, Cpu, Download as Down, Hammer, HardDrive, ShieldAlert, Wifi } from '@/components/icons'
import { Warning } from '@/components/pages/Warning'
import { Rise, Words } from '@/components/Rise'
import { Button, CopyButton, LinkPill } from '@/components/ui/Button'
import { saveEvent } from '@/lib/calendar'
import { useMedia } from '@/lib/motion'
import { FILE, OUT, RELEASE } from '@/lib/release'
import { CODE, REPO } from '@/lib/site'

const NEEDS = [
  [HardDrive, 'About 700 MB of free space', 'With the speech files.'],
  [Wifi, '239 MB more, once', 'Dash fetches its speech files while you set it up. You can go on meanwhile.'],
  [Cpu, '8 GB of memory is comfortable', 'No graphics card needed.'],
] as const
const STEPS: [string, string][] = [['Get the code', `git clone -b v${RELEASE.version} ${REPO}\ncd dash`], ['Install what it needs', 'py -3.12 -m venv .venv\n.venv\\Scripts\\pip install -r requirements.txt'], ['Open Dash', '.venv\\Scripts\\python -m dash_app']]

function remind() {
  const day = new Date()
  day.setDate(day.getDate() + 14); day.setHours(10, 0)
  saveEvent({ file: 'look-at-dash', title: 'See if Dash is out', about: `${location.origin}/download/`, from: day, minutes: 15 })
}

const Waiting = () => (
  <Rise className="mb-5 grid items-center gap-x-12 gap-y-6 rounded-[20px] border border-edge bg-tint px-6 py-6 text-warm-ink sm:px-8 lg:grid-cols-[1.1fr_1fr]">
    <div><p className="font-display text-[1.45rem] font-[600] leading-tight tracking-[-0.02em]">Not out yet.</p><p className="mt-1.5">The Windows version is built and tested. Until it is out, practise all 64 questions here.</p><p className="mt-4"><Button href="/practice/" kind="main" next>Practise a question now</Button></p></div>
    <div className="grid gap-5 border-warm/30 max-lg:border-t max-lg:pt-5 lg:border-l lg:pl-10">
      <div><p className="font-[650]">Be told by GitHub</p><p className="mt-1">With a free GitHub account: open the page, press Watch at the top, choose Custom, and tick Releases.</p><p className="mt-3"><Button size="small" href={REPO} icon={Bell}>Open the page to watch</Button></p></div>
      <div><p className="font-[650]">Or remind yourself</p><p className="mt-1">No account needed. Your calendar tells you to look here again in two weeks.</p><p className="mt-3"><Button size="small" icon={CalendarPlus} onClick={remind}>Add a reminder</Button></p></div>
    </div>
  </Rise>
)

const Copied = ({ text }: { text: string }) => (
  <div className="mt-3 flex items-start gap-3 rounded-[13px] border border-line bg-sunk p-3 pl-4"><pre className="min-w-0 grow whitespace-pre-wrap break-all py-1 font-mono text-[0.86rem]">{text}</pre><CopyButton text={text} /></div>
)

export function Download() {
  const phone = useMedia('(hover: none) and (pointer: coarse)')
  return (
    <>
      <section className="wrap pb-[clamp(76px,10vw,148px)]">
        {!OUT && <Waiting />}
        {phone && <Rise className="card mb-5 px-6 py-5 text-soft"><strong className="font-[600] text-ink">You are on a phone or tablet.</strong> Dash runs on Windows computers, so open this page on yours.</Rise>}
        <div className="grid gap-4 lg:grid-cols-[0.62fr_1fr] lg:gap-5">
          <Rise className="card lit flex flex-col p-6 sm:p-8">
            <span className="grid size-12 place-items-center rounded-[15px] bg-brand/14 text-brand"><svg viewBox="0 0 24 24" width={22} height={22} fill="currentColor" aria-hidden><path d="M3 3h8.4v8.4H3zM12.6 3H21v8.4h-8.4zM3 12.6h8.4V21H3zM12.6 12.6H21V21h-8.4z" /></svg></span>
            <h2 className="mt-6 text-[1.7rem]">Dash for Windows</h2>
            <p className="mt-1 text-soft">{RELEASE.needs}</p>
            <p className="mt-3 flex gap-2.5 text-[0.95rem] text-soft"><Check size={17} className="mt-1 shrink-0 text-good" />Built, and tested on Windows 11</p>
            <div className="mt-auto pt-8">{OUT ? <Button href={FILE} download kind="main" size="large" icon={Down} className="w-full">{`Download, ${RELEASE.size}`}</Button> : <Button disabled size="large" icon={Down} className="w-full">Not out yet</Button>}</div>
            {OUT && <p className="mt-3 break-all text-center text-[0.86rem] text-faint">{RELEASE.file}</p>}
          </Rise>
          <Rise i={1} className="card p-6 sm:p-8">
            <h2 className="text-[1.45rem]">Windows will ask if you are sure.</h2>
            <p className="mb-5 mt-1.5 text-soft">Dash has no paid certificate yet, so this is expected, once. Here is what to press.</p>
            <Warning />
          </Rise>
        </div>
        <Rise as="ul" className="mt-8 grid gap-x-8 gap-y-5 md:grid-cols-3">{NEEDS.map(([Icon, title, text]) => <li key={title} className="flex gap-3.5"><Icon size={20} className="mt-0.5 shrink-0 text-brand" /><span><span className="block font-[600]">{title}</span><span className="block text-[0.95rem] text-soft">{text}</span></span></li>)}</Rise>
      </section>
      <section className="deep">
        <div className="band wrap grid gap-12 lg:grid-cols-[1fr_1.1fr] lg:gap-20">
          <div>
            <Words className="h-two">Then five short steps.</Words>
            <Rise className="lead mt-5">Dash opens by itself after the installer. It asks for a free key, checks your sound, and gives you a first answer.</Rise>
            <Rise className="mt-7"><Button href="/setup/" next>See every step</Button></Rise>
          </div>
          <Rise i={2} className="card self-start p-6 sm:p-7">
            <p className="flex items-center gap-3 font-[600]"><ShieldAlert size={20} className="text-brand" />Check the file yourself <span className="font-normal text-faint">(optional)</span></p>
            <p className="mt-2 text-soft">For technical users. Every file has a checksum, a long number that changes when anything in the file changes. Run this in PowerShell{OUT ? '. It must print the number below.' : ' and compare it with the number on this page. It appears here with the download.'}</p>
            <Copied text={`Get-FileHash .\\${RELEASE.file}`} />
            {OUT && <><p className="mt-5 text-[0.95rem] font-[600]">SHA-256 checksum</p><Copied text={RELEASE.sha256} /></>}
          </Rise>
        </div>
      </section>
      {OUT && <section id="code" className="band wrap">
        <Words className="h-two">Run it from the code.</Words><Rise className="lead mt-4 max-w-2xl">For people who know a terminal. You need Git and Python 3.12.</Rise>
        <ol className="mt-9 grid gap-4 lg:grid-cols-3">
          {STEPS.map(([title, code], i) => (
            <Rise as="li" key={title} i={i} className="card flex flex-col p-6">
              <p className="font-[600]"><span className="tnum mr-2.5 text-brand">{i + 1}</span>{title}</p>
              <pre className="my-4 grow overflow-x-auto whitespace-pre-wrap break-words rounded-[13px] border border-line bg-sunk p-4 font-mono text-[0.84rem] leading-relaxed">{code}</pre>
              <div><CopyButton text={code} /></div>
            </Rise>
          ))}
        </ol>
        <Rise className="mt-6 flex flex-wrap gap-2.5"><LinkPill href={`${CODE}#build-the-installer`} icon={Hammer}>Build the installer yourself</LinkPill></Rise>
      </section>}
    </>
  )
}
