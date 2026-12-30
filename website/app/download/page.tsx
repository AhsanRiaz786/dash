import type { Metadata } from 'next'
import { MAC, SYSTEMS } from '@/lib/release'
import { PageTop } from '@/components/PageTop'
import { Download } from '@/components/pages/Download'
import { Right } from '@/components/sections/Honest'

export const metadata: Metadata = { title: 'Get Dash', description: `Dash for ${SYSTEMS}, free.` }

export default function Page() {
  return (
    <>
      <PageTop shape="download" mood="success" view="half" title={MAC ? 'Get Dash for Windows or Mac.' : 'Get Dash for Windows.'}>Free, with no account.</PageTop>
      <Download />
      <div className="border-t border-line"><Right /></div>
    </>
  )
}
