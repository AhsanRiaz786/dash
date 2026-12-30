'use client'
import { Bell, CalendarPlus, Cpu, Hammer, HardDrive, ShieldAlert, Wifi } from '@/components/icons'
import { Warning } from '@/components/pages/Warning'
import { MacLogo, WindowsLogo } from '@/components/Logos'
import { Rise, Words } from '@/components/Rise'
import { Systems } from '@/components/Systems'
import { Segments } from '@/components/ui/Choice'
import { Button, CopyButton, LinkPill } from '@/components/ui/Button'
import { saveEvent } from '@/lib/calendar'
import { useMedia } from '@/lib/motion'
import { MAC, MACS, OUT, RELEASE, SYSTEMS } from '@/lib/release'
import { useSystem } from '@/lib/system'
import { useEffect, useState } from 'react'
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
    <div><p className="font-display text-[1.45rem] font-[600] leading-tight tracking-[-0.01em]">Not out yet.</p><p className="mt-1.5">The Windows version is built and tested. Until it is out, practise all 64 questions here.</p><p className="mt-4"><Button href="/practice/" kind="main" next>Practise a question now</Button></p></div>
    <div className="grid gap-5 border-warm/30 max-lg:border-t max-lg:pt-5 lg:border-l lg:pl-10">
      <div><p className="font-[650]">Be told by GitHub</p><p className="mt-1">With a free GitHub account: open the page, press Watch at the top, choose Custom, and tick Releases.</p><p className="mt-3"><Button size="small" href={REPO} icon={Bell}>Open the page to watch</Button></p></div>
      <div><p className="font-[650]">Or remind yourself</p><p className="mt-1">No account needed. Your calendar tells you to look here again in two weeks.</p><p className="mt-3"><Button size="small" icon={CalendarPlus} onClick={remind}>Add a reminder</Button></p></div>
    </div>
  </Rise>
)

const SUMS = [[RELEASE.file, RELEASE.sha256], ...MACS.map(one => [one.file, one.sha256])]
const Copied = ({ text }: { text: string }) => (
  <div className="mt-3 flex items-start gap-3 rounded-[13px] border border-line bg-sunk p-3 pl-4"><pre className="min-w-0 grow whitespace-pre-wrap break-all py-1 font-mono text-[0.86rem]">{text}</pre><CopyButton text={text} /></div>
)

const FIRST: [string, string][] = [
  ['Open the file and drag Dash to Applications', 'Then open Dash from there. macOS says that it can’t check the app. Close that message.'],
  ['Press Open Anyway', 'It is in System Settings, under Privacy & Security, near the bottom. You do this once.'],
  ['Allow what you want to use', 'Dash asks for the microphone, for screen recording, which macOS needs to hear your calls, and for accessibility, which the shortcuts need.'],
]

const ASKS = [{ id: 'windows', label: 'On Windows', icon: WindowsLogo }, { id: 'mac', label: 'On a Mac', icon: MacLogo }]

/** What each system asks about an app without a paid certificate, and what to press. */
function Asked() {
  const mine = useSystem(), [picked, setPicked] = useState(''), at = MAC ? picked || mine : 'windows'
  useEffect(() => { if (location.hash === '#mac') setPicked('mac') }, [])
  return (
    <Rise id="ask" className="card mt-4 scroll-mt-28 p-6 sm:p-8 lg:mt-5">
      <div className="mb-7 flex flex-wrap items-center justify-between gap-x-8 gap-y-5">
        <div><h2 className="text-[1.6rem]">{at === 'mac' ? 'Your Mac will ask if you are sure.' : 'Windows will ask if you are sure.'}</h2><p className="mt-1.5 text-soft">Dash has no paid certificate yet, so this is expected, once. Here is what to press.</p></div>
        {MAC && <Segments label="Your computer" panel="asked" options={ASKS} value={at} onPick={setPicked} />}
      </div>
      <div id="asked" role={MAC ? 'tabpanel' : undefined} aria-label={at === 'mac' ? 'On a Mac' : 'On Windows'} key={at} className="appear">
        {at === 'windows' ? <Warning /> : (
          <div className="grid gap-x-12 gap-y-8 lg:grid-cols-2">
            <ol className="grid content-start gap-5">{FIRST.map(([title, text], i) => <li key={title} className="flex gap-3.5"><span className="tnum mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-tint text-[0.82rem] font-[650] text-warm-ink">{i + 1}</span><span><span className="block font-[600]">{title}</span><span className="block text-[0.95rem] text-soft">{text}</span></span></li>)}</ol>
            <div>
              <p className="text-soft">It installs and opens in our automatic tests, but nobody has used it day to day yet. Tell us what breaks.</p>
              <p className="mt-4 flex gap-3.5 text-[0.95rem] text-soft"><ShieldAlert size={18} className="mt-0.5 shrink-0 text-brand" />Do this only for the file from our own download page.</p>
              <p className="mt-5"><LinkPill href="#check" icon={ShieldAlert}>Check the file first</LinkPill></p>
            </div>
          </div>
        )}
      </div>
    </Rise>
  )
}

export function Download() {
  const phone = useMedia('(hover: none) and (pointer: coarse)')
  return (
    <>
      <section className="wrap pb-[clamp(76px,10vw,148px)]">
        {!OUT && <Waiting />}
        {phone && <Rise className="card mb-5 px-6 py-5 text-soft"><strong className="font-[600] text-ink">You are on a phone or tablet.</strong> Dash runs on {MAC ? SYSTEMS : 'Windows'} computers, so open this page on yours.</Rise>}
        {OUT && <Systems />}
        <Asked />
        <Rise as="ul" className="mt-8 grid gap-x-8 gap-y-5 md:grid-cols-3">{NEEDS.map(([Icon, title, text]) => <li key={title} className="flex gap-3.5"><Icon size={20} className="mt-0.5 shrink-0 text-brand" /><span><span className="block font-[600]">{title}</span><span className="block text-[0.95rem] text-soft">{text}</span></span></li>)}</Rise>
      </section>
      <section className="deep">
        <div className="band wrap grid gap-12 lg:grid-cols-[1fr_1.1fr] lg:gap-20">
          <div>
            <Words className="h-two">Then five short steps.</Words>
            <Rise className="lead mt-5">Dash opens by itself after the installer. It asks for a free key, checks your sound, and gives you a first answer.</Rise>
            <Rise className="mt-7"><Button href="/setup/" next>See every step</Button></Rise>
          </div>
          <Rise i={2} id="check" className="card scroll-mt-28 self-start p-6 sm:p-7">
            <p className="flex items-center gap-3 font-[600]"><ShieldAlert size={20} className="text-brand" />Check the file yourself <span className="font-normal text-faint">(optional)</span></p>
            <p className="mt-2 text-soft">For technical users. Every file has a checksum, a long number that changes when anything in the file changes. Run this{OUT ? ' and compare.' : ' and compare it with the number on this page. It appears here with the download.'}</p>
            <p className="mt-5 text-[0.95rem] font-[600]">In PowerShell on Windows</p><Copied text={`Get-FileHash .\\${RELEASE.file}`} />
            {MAC && <><p className="mt-5 text-[0.95rem] font-[600]">In Terminal on a Mac</p><Copied text={`shasum -a 256 ${MACS[0].file}`} /></>}
            {OUT && <><p className="mt-7 font-[600]">SHA-256 checksums</p>{SUMS.map(([name, sum]) => <div key={name} className="mt-4"><p className="break-all text-[0.9rem] text-soft">{name}</p><Copied text={sum} /></div>)}</>}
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
