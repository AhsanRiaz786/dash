import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Download } from '@/components/pages/Download'
import { Right } from '@/components/sections/Honest'

export const metadata: Metadata = { title: 'Get Dash', description: 'Dash for Windows and macOS. Free, open source, no account.' }

export default function Page() {
  return (
    <>
      <PageTop title="Get Dash for your computer.">Free and open source. No account, no trial, and nothing to pay later.</PageTop>
      <Download />
      <div className="border-t border-line"><Right /></div>
    </>
  )
}
