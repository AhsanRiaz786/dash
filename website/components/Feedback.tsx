'use client'
import { Bug, Lightbulb, Megaphone, Star } from '@/components/icons'
import { motion } from 'motion/react'
import { DropdownMenu as M } from 'radix-ui'
import { useState, type ComponentProps, type CSSProperties, type ReactNode } from 'react'
import { Button } from '@/components/ui/Button'
import { useFeedback, type FeedbackKind } from '@/lib/feedback'
import { GLIDE, useStill } from '@/lib/motion'

const KINDS = [['problem', 'Report a problem', Bug], ['idea', 'Suggest an idea', Lightbulb], ['review', 'Leave a review', Star]] as const
const away = { target: '_blank', rel: 'noreferrer' }

/** A tab at the edge of every page. Its menu grows out of it, and leads to the feedback page. */
export function Feedback() {
  const link = useFeedback(), [at, setAt] = useState(-1), still = useStill()
  return (
    <M.Root modal={false} onOpenChange={() => setAt(-1)}>
      <M.Trigger className="feedback needs-js group/b" aria-label="Feedback"><Megaphone size={19} /><span className="hidden sm:block">Feedback</span></M.Trigger>
      <M.Portal>
        <M.Content side="left" align="center" sideOffset={10} collisionPadding={12} className="pop isolate z-40 w-64 rounded-[18px] border border-line bg-panel p-1.5 text-ink shadow-[inset_0_1px_0_var(--gleam),0_22px_50px_-20px_rgb(0_0_0/0.4)]">
          {KINDS.map(([kind, label, Icon], i) => (
            <M.Item key={kind} asChild onFocus={() => setAt(i)} style={{ '--i': i } as CSSProperties}>
              <a href={link(kind)} {...away} className="appear group/b relative flex h-11 select-none items-center gap-3 rounded-[12px] px-3 text-[0.96rem] font-[540] outline-none">
                {at === i && <motion.span aria-hidden layoutId="feedback-row" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[12px] bg-sunk" />}
                <Icon size={18} className="text-brand" />{label}
              </a>
            </M.Item>
          ))}
          <p className="mx-3 mt-1.5 border-t border-line pb-2 pt-2.5 text-[0.84rem] leading-snug text-faint">Opens the feedback page. Your note goes to the maker.</p>
        </M.Content>
      </M.Portal>
    </M.Root>
  )
}

export function FeedbackButton({ kind, children, size, main }: { kind: FeedbackKind; children: ReactNode; size?: 'small'; main?: boolean }) {
  const link = useFeedback(), [, , Icon] = KINDS.find(([name]) => name === kind)!
  return <Button href={link(kind)} icon={Icon} size={size} kind={main ? 'main' : 'plain'}>{children}</Button>
}

export function FeedbackLink({ kind, ...rest }: { kind: FeedbackKind } & Omit<ComponentProps<'a'>, 'href'>) {
  const link = useFeedback()
  return <a href={link(kind)} {...away} {...rest} />
}
