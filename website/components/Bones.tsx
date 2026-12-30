import { Pixels, SKULL } from '@/components/ui/Pixels'

/** The mascot when it means it: only a face, in black and white dots, and it does not move. One eye lights up at the end. */
export const Bones = ({ lit }: { lit: boolean }) => <Pixels rows={SKULL} className="bones">{lit && <rect className="bones-eye" x="28" y="10" width="3" height="4" />}</Pixels>
