'use client'
import { AudioLines, Bell, Copy, FileText, History, Inbox, MessagesSquare, Pencil, Settings, Trash2 } from '@/components/icons'
import { useState } from 'react'
import { Overlay } from '@/components/product/Overlay'
import { Roll } from '@/components/Roll'
import { Button } from '@/components/ui/Button'
import { Bars, Line, Table } from '@/components/ui/Data'
import { Calendar } from '@/components/ui/Dates'
import { Dialog, Menu, say, Sheet, Tip } from '@/components/ui/Over'
import { Sidebar, TabBar } from '@/components/ui/Places'
import { Bone, Card, Chip, Compare, Empty, Receipt, Stars, Tag, Timeline } from '@/components/ui/Show'
import { As, Group, Row } from './Frame'

const PLACES = [{ id: 'live', label: 'Live', icon: AudioLines }, { id: 'practice', label: 'Practice', icon: MessagesSquare }, { id: 'history', label: 'History', icon: History }, { id: 'notes', label: 'Notes', icon: FileText }]
const ROUNDS = [['Mon', 3], ['Tue', 5], ['Wed', 2], ['Thu', 8], ['Fri', 6]].map(([label, value]) => ({ label: String(label), value: Number(value) }))
const Half = ({ dark }: { dark?: boolean }) => <div className={`grid h-52 place-items-center text-[1.4rem] font-[600] ${dark ? 'bg-[#17120f] text-[#f5f0ec]' : 'bg-tint text-warm-ink'}`}>{dark ? 'With your notes' : 'Without notes'}</div>

export function Views() {
  const [dialog, setDialog] = useState(false), [sheet, setSheet] = useState(false), [place, setPlace] = useState('live'), [rate, setRate] = useState(3), [day, setDay] = useState<Date>(), [count, setCount] = useState(64)
  return (
    <>
      <Group id="over" title="Above the page">
        <Row name="Menu"><Menu trigger={<Button>Open the menu</Button>} items={[{ label: 'Copy', icon: Copy, onPick: () => say('Copied', 'good'), keys: 'Ctrl C' }, { label: 'Rename', icon: Pencil, onPick: () => say('Nothing to rename here') }, { label: 'Not available', icon: Settings, onPick: () => {}, disabled: true }, { label: 'Delete', icon: Trash2, onPick: () => say('Deleted', 'plain', { label: 'Undo', run: () => say('It is back', 'good') }), danger: true }]} /></Row>
        <Row name="Dialog and side panel"><Button onClick={() => setDialog(true)}>Open the dialog</Button><Button onClick={() => setSheet(true)}>Open the panel</Button></Row>
        <Row name="Notification"><Button icon={Bell} onClick={() => say('Your settings are in', 'good')}>Success</Button><Button icon={Bell} onClick={() => say('Groq did not answer', 'bad', { label: 'Try again', run: () => say('It works now', 'good') })}>Error with a way out</Button><Button icon={Bell} onClick={() => say('A new version is ready')}>Plain</Button></Row>
        <Row name="Tooltip"><Tip text="Shown on hover and on focus"><Button>Point at me</Button></Tip></Row>
      </Group>
      <Group id="cards" title="Cards and lists">
        <Row name="Card" wide><div className="grid gap-4 sm:grid-cols-2"><Card><Chip icon={FileText} /><p className="mt-4 font-[600]">A soft light follows the pointer</p><p className="text-soft">Only with a mouse, and not when less movement is on.</p></Card><Card aria-busy><Bone className="size-7" /><Bone className="mt-4 h-5 w-2/3" /><Bone className="mt-3 h-4 w-full" /><Bone className="mt-2 h-4 w-4/5" /></Card></div></Row>
        <Row name="Labels"><Tag>New</Tag><Tag tone="good">Works</Tag><Tag tone="bad">In use</Tag><Tag tone="cool">Heard</Tag><Tag tone="plain">Later</Tag></Row>
        <Row name="Stars"><As state="Choose"><Stars label="Your rating" value={rate} onRate={setRate} /></As><As state="Read only"><Stars label="Rating" value={4} /></As></Row>
        <Row name="Before and after" wide><Compare label="Compare the two" before={<Half />} after={<Half dark />} /></Row>
        <Row name="Timeline" wide><Timeline steps={[{ title: 'Downloaded', note: 'The installer is on your computer.', when: '10:02' }, { title: 'Setting up', note: 'Speech files are on their way.', when: '10:04', state: 'now' }, { title: 'First answer', note: 'About two minutes from now.', state: 'next' }]} /></Row>
        <Row name="Price receipt" wide><div className="max-w-sm"><Receipt title="What Dash costs" rows={[{ label: 'The app', value: '$0' }, { label: 'Answers', note: 'Paid to your provider', value: 'Their price' }]} total={{ label: 'To us', value: '$0' }} /></div></Row>
        <Row name="Nothing here" wide><Card><Empty icon={Inbox} title="No answers yet" note="They appear here after your first question."><Button size="small" next href="#cards">Ask one</Button></Empty></Card></Row>
      </Group>
      <Group id="data" title="Data">
        <Row name="Table" wide><Table label="Practice rounds" columns={[{ id: 'topic', label: 'Topic' }, { id: 'rounds', label: 'Rounds', right: true }, { id: 'words', label: 'Average words', right: true }]} rows={[{ topic: 'About you', rounds: 6, words: 88 }, { topic: 'Situations', rounds: 4, words: 121 }, { topic: 'Leading a team', rounds: 2, words: 74 }]} /></Row>
        <Row name="Charts" wide><div className="grid gap-6 md:grid-cols-2"><Bars label="Questions answered this week" data={ROUNDS} /><Line label="Words in each answer" points={ROUNDS.map(r => ({ ...r, value: r.value * 12 + 40 }))} /></div></Row>
        <Row name="Calendar" wide><div className="max-w-sm"><Calendar value={day} onPick={setDay} /></div></Row>
        <Row name="Rolling number"><span className="tnum font-display text-[2.6rem] font-[600] leading-none"><Roll value={count} /></span><Button onClick={() => setCount(count + 37)}>Add some</Button></Row>
      </Group>
      <Group id="app" title="App pieces">
        <Row name="Sidebar and tab bar" wide><div className="grid items-end gap-6 md:grid-cols-2"><Sidebar label="Pages" places={PLACES} value={place} onPick={setPlace} /><TabBar label="Pages on a phone" places={PLACES} value={place} onPick={setPlace} /></div></Row>
        <Row name="Answer window" wide><div className="deep grid gap-5 rounded-[20px] p-6 lg:grid-cols-2">{(['listening', 'hearing', 'thinking', 'done'] as const).map(phase => <As key={phase} state={{ listening: 'Listening', hearing: 'Hearing a voice', thinking: 'Thinking', done: 'Answered' }[phase]}><Overlay phase={phase} ask="Why did the release move to Thursday?" answer="The payment sandbox changes on Wednesday. Thursday gives **one full day** of tests." /></As>)}</div></Row>
      </Group>
      <Dialog open={dialog} onOpen={setDialog} title="Delete all history?" note="Every saved question and answer goes. This cannot be undone." actions={<><Button onClick={() => setDialog(false)}>Cancel</Button><Button kind="main" icon={Trash2} onClick={() => { setDialog(false); say('Nothing was deleted, this is only a sample', 'good') }}>Delete all</Button></>} />
      <Sheet open={sheet} onOpen={setSheet} title="Settings"><p className="text-soft">A panel for longer things. Escape closes it.</p></Sheet>
    </>
  )
}
