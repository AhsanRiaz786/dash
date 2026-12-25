import { Mic, MonitorUp, PhoneOff, Video } from 'lucide-react'
import { Wave } from './Wave'

/** The app someone is in when the question comes: a call, drawn quietly behind the overlay. */
export const CallWindow = ({ talking }: { talking: boolean }) => (
  <div aria-hidden className="absolute inset-x-4 bottom-[84px] top-16 -z-10 flex flex-col gap-3 rounded-[22px] border border-line/70 bg-[#1f1a17] p-3 sm:inset-x-7 sm:bottom-[96px] sm:top-20 sm:right-24">
    <div className="grid flex-1 grid-cols-2 gap-3">
      {['Sam', 'You'].map((name, i) => (
        <div key={name} className={`relative grid place-items-end rounded-[15px] border p-3 transition-colors duration-300 ${!i && talking ? 'border-warm/70 bg-[#2b221d]' : 'border-transparent bg-[#27211d]'}`}>
          <span className="flex items-center gap-2 justify-self-start text-[0.84rem] text-faint">{name}{!i && <Wave on={talking} className="h-4 w-20" />}</span>
        </div>
      ))}
    </div>
    <div className="flex justify-center gap-2 text-faint">{[Mic, Video, MonitorUp, PhoneOff].map((Icon, i) => <span key={i} className={`grid size-9 place-items-center rounded-full ${i === 3 ? 'bg-[#6b1f33] text-[#ffc2d1]' : 'bg-white/[0.06]'}`}><Icon size={16} /></span>)}</div>
  </div>
)
