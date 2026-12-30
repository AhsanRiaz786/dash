import { Pixels, STERN } from '@/components/ui/Pixels'

/** The mascot when it means it: in black and white dots, and it does not move. One eye lights up at the end. */
export const Stern = ({ lit }: { lit: boolean }) => <Pixels rows={STERN} className="stern">{lit && <rect className="stern-eye" x="23" y="12" width="2" height="2" />}</Pixels>
