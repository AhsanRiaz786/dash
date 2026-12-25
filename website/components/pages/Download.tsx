'use client'
import { Bell, CalendarPlus, Check, Download as Down, Hammer, Hourglass, ShieldAlert } from 'lucide-react'
import { siApple } from 'simple-icons'
import { SystemSwitch } from '@/components/pages/SystemSwitch'
import { Rise, Words } from '@/components/Rise'
import { Button, CopyButton, LinkPill } from '@/components/ui/Button'
import { Tag } from '@/components/ui/Show'
import { saveEvent } from '@/lib/calendar'
import { useMedia } from '@/lib/motion'
import { useSystem } from '@/lib/platform'
import { fileUrl, OUT, RELEASE, type Platform } from '@/lib/release'
import { REPO } from '@/lib/site'

const System = ({ id }: { id: Platform }) => <svg viewBox="0 0 24 24" width={22} height={22} fill="currentColor" aria-hidden><path d={id === 'windows' ? 'M3 3h8.4v8.4H3zM12.6 3H21v8.4h-8.4zM3 12.6h8.4V21H3zM12.6 12.6H21V21h-8.4z' : siApple.path} /></svg>

function One({ id, mine }: { id: Platform; mine: boolean }) {
  const { title, needs, state, size } = RELEASE.files[id], Status = id === 'windows' ? Check : Hourglass
  return (
    <div className={`card lit flex h-full flex-col p-6 sm:p-7 ${mine ? 'ring-2 ring-brand' : ''}`}>
      <div className="flex items-start justify-between gap-3"><span className="grid size-12 place-items-center rounded-[15px] bg-brand/14 text-brand"><System id={id} /></span>{mine && <Tag>Your computer</Tag>}</div>
      <h2 className="mt-6 text-[1.5rem]">{title}</h2>
      <p className="mt-1 text-soft">{needs}</p>
      <p className="mt-3 flex gap-2.5 text-[0.95rem] text-soft"><Status size={17} strokeWidth={2.4} className={`mt-1 shrink-0 ${id === 'windows' ? 'text-good' : 'text-faint'}`} />{state}</p>
      <div className="mt-auto pt-7">
        {OUT && RELEASE.files[id].ready
          ? <Button href={fileUrl(id)} download kind={mine ? 'main' : 'plain'} icon={Down} className="w-full">{`Download ${RELEASE.version}${size ? `, ${size}` : ''}`}</Button>
          : <Button disabled icon={Down} className="w-full">Not out yet</Button>}
      </div>
    </div>
  )
}

const STEPS: Record<'windows' | 'mac', [string, string][]> = {
  windows: [['Get the code', `git clone ${REPO}\ncd dash`], ['Install what it needs', 'py -3.12 -m venv .venv\n.venv\\Scripts\\pip install -r requirements.txt'], ['Open Dash', '.venv\\Scripts\\python -m dash_app']],
  mac: [['Get the code', `git clone ${REPO}\ncd dash`], ['Install what it needs', 'python3.12 -m venv .venv\n.venv/bin/pip install -r requirements.txt'], ['Open Dash', '.venv/bin/python -m dash_app']],
}

function remind() {
  const day = new Date()
  day.setDate(day.getDate() + 14); day.setHours(10, 0)
  saveEvent({ file: 'look-at-dash', title: 'See if Dash is out', about: `${location.origin}/download/`, from: day, minutes: 15 })
}

export function Download() {
  const system = useSystem(), phone = useMedia('(hover: none) and (pointer: coarse)'), ids = Object.keys(RELEASE.files) as Platform[]
  return (
    <>
      <section className="wrap pb-[clamp(76px,10vw,148px)]">
        {!OUT && (
          <Rise className="mb-5 grid items-center gap-x-12 gap-y-6 rounded-[20px] border border-warm/40 bg-tint px-6 py-6 text-warm-ink sm:px-8 lg:grid-cols-[1.1fr_1fr]">
            <div><p className="font-display text-[1.45rem] font-[600] leading-tight tracking-[-0.02em]">Not out yet.</p><p className="mt-1.5">The Windows version is built and tested. The Mac version waits for a test on a real Mac. Until then, practise all 64 questions here.</p><p className="mt-4"><Button href="/practice/" kind="main" next>Practise a question now</Button></p></div>
            <div className="grid gap-5 border-warm/30 max-lg:border-t max-lg:pt-5 lg:border-l lg:pl-10">
              <div><p className="font-[650]">Be told by GitHub</p><p className="mt-1">With a free GitHub account: open the page, press Watch at the top, choose Custom, and tick Releases.</p><p className="mt-3"><Button size="small" href={REPO} icon={Bell}>Open the page to watch</Button></p></div>
              <div><p className="font-[650]">Or remind yourself</p><p className="mt-1">No account needed. Your calendar tells you to look here again in two weeks.</p><p className="mt-3"><Button size="small" icon={CalendarPlus} onClick={remind}>Add a reminder</Button></p></div>
            </div>
          </Rise>
        )}
        <div className="grid gap-4 lg:grid-cols-3">{ids.map((id, i) => <Rise key={id} i={i}><One id={id} mine={!phone && id === (system === 'mac' ? 'mac-arm' : 'windows')} /></Rise>)}</div>
        <Rise className="mt-5 grid gap-x-4 gap-y-2 text-[0.95rem] text-soft md:grid-cols-3"><p>Free space: about 700 MB, with the speech files.</p><p>Memory: 8 GB is comfortable. No graphics card needed.</p><p>Which Mac? Open the Apple menu, then About This Mac.</p></Rise>
        {phone && <Rise className="card mt-5 px-6 py-5 text-soft"><strong className="font-[600] text-ink">You are on a phone or tablet.</strong> Dash runs on computers, so open this page on yours.</Rise>}
      </section>
      <section className="deep">
        <div className="band wrap grid gap-12 lg:grid-cols-[1fr_1.1fr] lg:gap-20">
          <div>
            <Words className="h-two">Your computer will ask if you are sure.</Words>
            <Rise className="lead mt-5">Dash has no paid certificate yet, so Windows says “Windows protected your PC” and macOS says it could not check the app. That is expected, once. The guide shows what to press.</Rise>
            <Rise className="mt-7"><Button href="/setup/#open" next>See what to press</Button></Rise>
          </div>
          <Rise i={2} className="card self-start p-6 sm:p-7">
            <p className="flex items-center gap-3 font-[600]"><ShieldAlert size={20} className="text-brand" />Check the file yourself <span className="font-normal text-faint">(optional)</span></p>
            <p className="mt-2 text-soft">For technical users. Each release lists a fingerprint for every file: run this and compare.</p>
            {(['windows', 'mac'] as const).map(on => on === system && <pre key={on} className="appear mt-4 whitespace-pre-wrap break-all rounded-[13px] border border-line bg-sunk p-4 font-mono text-[0.86rem]">{on === 'windows' ? `Get-FileHash .\\${RELEASE.files.windows.file}` : `shasum -a 256 ${RELEASE.files['mac-arm'].file}`}</pre>)}
          </Rise>
        </div>
      </section>
      {OUT && <section id="code" className="band wrap">
        <div className="flex flex-wrap items-end justify-between gap-6"><div><Words className="h-two">Run it from the code.</Words><Rise className="lead mt-4 max-w-2xl">For people who know a terminal. You need Git and Python 3.12.</Rise></div><SystemSwitch /></div>
        <ol className="mt-9 grid gap-4 lg:grid-cols-3">
          {STEPS[system].map(([title, code], i) => (
            <Rise as="li" key={title} i={i} className="card flex flex-col p-6">
              <p className="font-[600]"><span className="tnum mr-2.5 text-brand">{i + 1}</span>{title}</p>
              <pre className="my-4 grow overflow-x-auto whitespace-pre-wrap break-words rounded-[13px] border border-line bg-sunk p-4 font-mono text-[0.84rem] leading-relaxed">{code}</pre>
              <div><CopyButton text={code} /></div>
            </Rise>
          ))}
        </ol>
        <Rise className="mt-6 flex flex-wrap gap-2.5"><LinkPill href={`${REPO}#build-the-installer`} icon={Hammer}>Build the installer yourself</LinkPill></Rise>
      </section>}
    </>
  )
}
