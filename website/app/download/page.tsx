import type { Metadata } from 'next'
import { PageTop } from '@/components/PageTop'
import { Download } from '@/components/pages/Download'
import { Right } from '@/components/sections/Honest'

export const metadata: Metadata = { title: 'Get Dash', description: 'Dash for Windows and macOS, free.' }

export default function Page() {
  return (
    <>
      <PageTop title="Get Dash for your computer.">Free. There is no Dash account, no trial, and nothing to pay us later.</PageTop>
      <Download />
      <div className="border-t border-line"><Right /></div>
    </>
  )
}
