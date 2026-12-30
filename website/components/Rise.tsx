'use client'
import { useLayoutEffect, useEffect, useRef, type CSSProperties, type ElementType, type ReactNode } from 'react'
import { isStill, onceSeen } from '@/lib/motion'

const useEarly = typeof window === 'undefined' ? useEffect : useLayoutEffect

/** Content that arrives when it is scrolled to. Without scripts it is simply there. */
export function useArrival(name: 'rise' | 'words') {
  const ref = useRef<HTMLElement>(null)
  useEarly(() => {
    const element = ref.current
    if (!element || isStill() || element.getBoundingClientRect().top < innerHeight * 0.94) return
    element.dataset[name] = 'wait'
    return onceSeen(element, () => { element.dataset[name] = 'in' })
  }, [name])
  return ref
}

type Props = { as?: ElementType; i?: number; className?: string; style?: CSSProperties; children?: ReactNode; id?: string }

export function Rise({ as: Tag = 'div', i = 0, style, ...rest }: Props) {
  const ref = useArrival('rise')
  return <Tag ref={ref} style={{ ...style, '--i': i } as CSSProperties} {...rest} />
}

/** A heading whose letters come up one after the other. It is read out as a whole. */
export function Words({ as: Tag = 'h2', children, className = 'h-one', id }: { as?: ElementType; children: string; className?: string; id?: string }) {
  const ref = useArrival('words')
  let n = 0
  return (
    <Tag ref={ref} id={id} className={className} aria-label={children.replace(/\s+/g, ' ')}>
      {children.split(/ |(?<=\n)/).map((word, i) => (
        <span key={i} aria-hidden><span className="word">{[...word.trimEnd()].map((letter, j) => <span key={j} style={{ '--i': n++ } as CSSProperties}>{letter}</span>)}</span>{word.endsWith('\n') ? <br /> : ' '}</span>
      ))}
    </Tag>
  )
}
