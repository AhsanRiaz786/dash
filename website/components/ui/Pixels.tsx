import type { CSSProperties } from 'react'

// Pictures and letters made of square dots. A row is one line of dots, and everything but # is empty.
const both = (half: string[]) => half.map(row => row + [...row].reverse().join(''))
const FLAME = ['...........###', '......########', '...###########', '......########', '#..###########', '..############', '....##########', '.......#######', '..#..#########', '.......#######', '..........####']
/** The flame is laid behind the left side of a round head. */
const lit = (head: string[], down: number) => head.map((row, y) => {
  const flame = (FLAME[y - down] ?? '').padEnd(14, '.')
  return flame.slice(0, 11) + [...row].map((dot, x) => (dot === ' ' ? flame[11 + x] ?? '.' : dot)).join('')
})
export const SKULL = lit(both([
  '      ######', '    ########', '   #########', '  ##########', ' ###########', ' ###########', '############', '############',
  '##.#########', '##...#######', '##.....#####', '##......####', '##......####', '###.....###.', ' ###...####.', ' ##########.',
  '  ##########', '   #########', '    .........'.slice(0, 12), '    #.##.##.#', '    #.##.##.#', '    #........', '    #.##.##.#', '    #.##.##.#', '    ##.......', '     #######', '      ######',
].map(row => row.slice(0, 12))), 1)

const LETTERS: Record<string, string[]> = {
  D: ['####.', '#...#', '#...#', '#...#', '#...#', '#...#', '####.'], N: ['#...#', '##..#', '##..#', '#.#.#', '#..##', '#..##', '#...#'],
  Y: ['#...#', '#...#', '.#.#.', '..#..', '..#..', '..#..', '..#..'],
  a: ['', '', '.##.', '...#', '.###', '#..#', '.###'], b: ['#...', '#...', '###.', '#..#', '#..#', '#..#', '###.'], d: ['...#', '...#', '.###', '#..#', '#..#', '#..#', '.###'],
  e: ['', '', '.##.', '#..#', '####', '#...', '.###'], g: ['', '', '.###', '#..#', '#..#', '#..#', '.###', '...#', '.##.'], h: ['#...', '#...', '###.', '#..#', '#..#', '#..#', '#..#'],
  i: ['#', '', '#', '#', '#', '#', '#'], k: ['#...', '#...', '#..#', '#.#.', '##..', '#.#.', '#..#'], l: ['#', '#', '#', '#', '#', '#', '#'], m: ['', '', '####.', '#.#.#', '#.#.#', '#.#.#', '#.#.#'], n: ['', '', '###.', '#..#', '#..#', '#..#', '#..#'],
  o: ['', '', '.##.', '#..#', '#..#', '#..#', '.##.'], p: ['', '', '###.', '#..#', '#..#', '#..#', '###.', '#...', '#...'], r: ['', '', '#.##', '##..', '#...', '#...', '#...'],
  s: ['', '', '.###', '#...', '.##.', '...#', '###.'], t: ['.#.', '.#.', '###', '.#.', '.#.', '.#.', '.##'], u: ['', '', '#..#', '#..#', '#..#', '#..#', '.###'],
  v: ['', '', '#...#', '#...#', '.#.#.', '.#.#.', '..#..'], w: ['', '', '#...#', '#...#', '#.#.#', '#.#.#', '.#.#.'], '.': ['', '', '', '', '', '', '#'], '’': ['#', '#'],
}
const path = (rows: string[]) => rows.map((row, y) => [...row.matchAll(/#+/g)].map(run => `M${run.index} ${y}h${run[0].length}v1h-${run[0].length}z`).join('')).join('')

/** One picture. A dot is as large as `--dot` says where it stands. */
export function Pixels({ rows, high = rows.length, className = '', children }: { rows: string[]; high?: number; className?: string; children?: React.ReactNode }) {
  const wide = Math.max(...rows.map(row => row.length))
  return <svg aria-hidden viewBox={`0 0 ${wide} ${high}`} shapeRendering="crispEdges" className={`pixels ${className}`} style={{ '--w': wide, '--h': high } as CSSProperties}><path d={path(rows)} />{children}</svg>
}
export const Letter = ({ of }: { of: string }) => <Pixels rows={LETTERS[of] ?? ['']} high={9} />
