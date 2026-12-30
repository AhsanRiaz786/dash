import { Pixels, STERN } from '@/components/ui/Pixels'

/** The mascot when it means it: in black and white dots, and it does not move. At the end both eyes are wide, black and empty. */
export const Stern = ({ hollow }: { hollow: boolean }) => <Pixels rows={STERN} className="stern">{hollow && [12, 22].map(x => <path key={x} className="stern-eye" d={`M${x + 1} 8h4v1h1v5h-1v1h-4v-1h-1v-5h1z`} />)}</Pixels>
