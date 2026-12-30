'use client'
import Link from 'next/link'
import type { ReactNode } from 'react'
import { ChevronRight } from '@/components/icons'
import { GetFile, GetFor } from '@/components/Get'
import { Logo } from '@/components/Logos'
import { Rise } from '@/components/Rise'
import { MAC, MACS, RELEASE } from '@/lib/release'
import type { System } from '@/lib/system'

function Computer({ of, name, needs, mark, note, children, i }: { of: System; name: string; needs: string; mark?: string; note: string; children: ReactNode; i: number }) {
  return (
    <Rise i={i} id={of} className="card os-card flex scroll-mt-28 flex-col p-6 text-left sm:p-8">
      <div className="flex items-start justify-between gap-4">
        <span className="os-tile grid size-[76px] place-items-center rounded-[22px]"><Logo of={of} size={of === 'mac' ? 42 : 36} /></span>
        {mark && <span className="rounded-full border border-edge bg-tint px-3 py-1 text-[0.84rem] font-[600] text-warm-ink">{mark}</span>}
      </div>
      <h3 className="mt-6 text-[clamp(1.7rem,1.4rem+1.2vw,2.3rem)]">{name}</h3>
      <p className="mt-1.5 text-soft">{needs}</p>
      <div className="mt-auto grid gap-2.5 pt-7">{children}</div>
      <p className="mt-4 text-[0.9rem] text-soft">{note}</p>
    </Rise>
  )
}

/** Dash for each kind of computer. The first page and the download page show the same two. */
export function Systems() {
  return (
    <div className={`grid gap-4 lg:gap-5 ${MAC ? 'lg:grid-cols-2' : 'max-w-2xl'}`}>
      <Computer of="windows" name="Windows" needs={RELEASE.needs} mark="Tested on Windows 11" note={`Version ${RELEASE.version}, ${RELEASE.size}. Windows asks once if you trust it.`} i={0}>
        <GetFor system="windows" lead className="h-[64px]! w-full rounded-[20px]!" />
        <Link href="/setup/" className="get press relative flex min-h-[64px] items-center gap-4 plain-get rounded-[20px] bg-raised px-5 py-3 active:scale-[0.985]"><span aria-hidden className="get-flood" /><span className="min-w-0 grow"><span className="block font-[600]">See the setup first</span><span className="block text-[0.9rem] opacity-75">Five short steps, with pictures</span></span><ChevronRight size={19} className="shrink-0" /></Link>
      </Computer>
      {MAC && <Computer of="mac" name="Mac" needs="macOS 13 or newer" mark="Early version" note="Not sure which? Open the Apple menu, then About This Mac." i={1}>
        {MACS.map(one => <GetFile key={one.file} href={one.href} title={one.chip} note={one.about} size={one.size} />)}
      </Computer>}
    </div>
  )
}
