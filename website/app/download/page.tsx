import type { Metadata } from 'next'
import { MAC, SYSTEMS } from '@/lib/release'
import { PageTop } from '@/components/PageTop'
import { Download } from '@/components/pages/Download'
import { Right } from '@/components/sections/Honest'

export const metadata: Metadata = { title: 'Get Dash', description: `Dash for ${SYSTEMS}, free.` }

export default function Page() {
  return (
    <>
      <PageTop mood="success" view="half" title={MAC ? 'Get Dash for Windows or Mac.' : 'Get Dash for Windows.'}>Free. There is no Dash account, no trial, and nothing to pay us later.</PageTop>
      <Download />
      <div className="border-t border-line"><Right /></div>
    </>
  )
}
