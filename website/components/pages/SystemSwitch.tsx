'use client'
import { Segments } from '@/components/ui/Choice'
import { setSystem, useSystem } from '@/lib/platform'

export const SystemSwitch = () => <Segments label="Your computer" value={useSystem()} onPick={setSystem} options={[{ id: 'windows', label: 'Windows' }, { id: 'mac', label: 'Mac' }]} />
