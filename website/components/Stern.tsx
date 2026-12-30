import { Pixels, STERN } from '@/components/ui/Pixels'

const EYES = [12, 22].map(x => `M${x + 1} 8h4v1h1v5h-1v1h-4v-1h-1v-5h1z`).join(''), MOUTH = 'M18 17h4v1h-4z'
/** The mascot when it means it: in black and white dots, and it does not move. Its eyes are black and empty. At the end its mouth is gone too. */
export const Stern = ({ mute }: { mute: boolean }) => <Pixels rows={STERN} className="stern"><path className="stern-face" d={mute ? EYES : EYES + MOUTH} /></Pixels>
