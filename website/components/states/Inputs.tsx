'use client'
import { Download, Heart, KeyRound, Laptop, Mic, Moon, Pin, Sun } from '@/components/icons'
import { useState } from 'react'
import { Button, CopyButton, IconButton, LinkPill, SendButton, type Kind } from '@/components/ui/Button'
import { ChoiceCards, Segments, Select, Slide, Toggle } from '@/components/ui/Choice'
import { ThemePicker } from '@/components/ThemeMenu'
import { DatePicker, TimePicker } from '@/components/ui/Dates'
import { FileDrop, type Dropped } from '@/components/ui/Drop'
import { Area, Field, SearchBox } from '@/components/ui/Field'
import { As, Group, Held, Row, sample } from './Frame'

const Look = ({ kind, name }: { kind: Kind; name: string }) => (
  <Row name={name}>
    <As state="Normal"><Button kind={kind} icon={Download} onClick={sample}>Get Dash</Button></As>
    <As state="Hover"><Held as="hover"><Button kind={kind} icon={Download} onClick={sample}>Get Dash</Button></Held></As>
    <As state="Pressed"><Held as="pressed"><Button kind={kind} icon={Download} onClick={sample}>Get Dash</Button></Held></As>
    <As state="Focused"><Held as="focus"><Button kind={kind} icon={Download} onClick={sample}>Get Dash</Button></Held></As>
    <As state="Loading"><Button kind={kind} busy>Getting it</Button></As>
    <As state="Disabled"><Button kind={kind} icon={Download} disabled>Get Dash</Button></As>
  </Row>
)

export function Inputs() {
  const [theme, setTheme] = useState('light'), [on, setOn] = useState(true), [size, setSize] = useState(60), [card, setCard] = useState('call'), [who, setWho] = useState(''), [day, setDay] = useState<Date>(), [time, setTime] = useState('18:00'), [words, setWords] = useState('hash'), [pin, setPin] = useState(true)
  const [files, setFiles] = useState<Dropped[]>([{ name: 'Résumé 2026.pdf', size: 184_000, state: 'ready' }, { name: 'A very long name for a set of lecture notes from last spring.docx', size: 920_000, state: 'reading' }, { name: 'holiday.png', size: 2_400_000, state: 'refused', why: 'Dash reads text, not pictures' }])
  return (
    <>
      <Group id="buttons" title="Buttons">
        <Look kind="main" name="Main" /><Look kind="plain" name="Plain" /><Look kind="ghost" name="Quiet" /><Look kind="dark" name="On a menu" />
        <Row name="With a next step"><Button kind="main" size="large" next onClick={sample}>See the setup</Button><Button next onClick={sample}>See the setup</Button><Button size="small" next onClick={sample}>See the setup</Button></Row>
        <Row name="Icon only"><As state="Normal"><IconButton icon={Heart} label="Like" /></As><As state="Chosen"><IconButton icon={Pin} label="Keep open" on={pin} onClick={() => setPin(!pin)} /></As><As state="Disabled"><IconButton icon={Heart} label="Like" disabled /></As></Row>
        <Row name="Copy and send"><As state="Press to copy"><CopyButton text="Dash" /></As><As state="Ready"><SendButton onClick={sample} /></As><As state="Working, press to stop"><SendButton working onStop={sample} /></As><As state="Nothing to send"><SendButton disabled /></As></Row>
        <Row name="Link pills"><As state="Link"><LinkPill href="#buttons">See the steps</LinkPill></As><As state="Choice"><LinkPill onClick={sample}>Situations</LinkPill></As><As state="Chosen"><LinkPill chosen onClick={sample}>About you</LinkPill></As></Row>
      </Group>
      <Group id="fields" title="Fields">
        <Row name="Text" wide>
          <div className="grid gap-5 md:grid-cols-2">
            <Field label="Normal" placeholder="Paste your key" icon={KeyRound} /><Field label="With a note" note="Kept by your system." defaultValue="A name" />
            <Field label="Error" error="That key did not work. Copy it again." defaultValue="gsk_…" icon={KeyRound} /><Field label="Success" good="It works and is saved." defaultValue="•••• 4f2a" icon={KeyRound} />
            <Field label="Disabled" placeholder="Not needed for Ollama" disabled /><SearchBox label="Search box" value={words} onValue={setWords} count="3 found" />
          </div>
          <Area label="Longer text" placeholder="Say it out loud, then write it down." note="Grows with the text." />
        </Row>
        <Row name="Dropdown" wide><div className="grid gap-5 md:grid-cols-3"><As state="Normal"><Select wide label="Provider" value={who} onPick={setWho} options={[{ id: 'groq', label: 'Groq' }, { id: 'gemini', label: 'Google Gemini' }, { id: 'ollama', label: 'Ollama' }]} /></As><As state="Error"><Select wide label="Provider with error" value="" onPick={() => {}} error="Choose one" options={[{ id: 'groq', label: 'Groq' }]} /></As><As state="Disabled"><Select wide label="Provider, off" value="groq" onPick={() => {}} disabled options={[{ id: 'groq', label: 'Groq' }]} /></As></div></Row>
        <Row name="Date and time" wide><div className="grid gap-5 md:grid-cols-3"><DatePicker label="Day" value={day} onPick={setDay} /><DatePicker label="Day with error" onPick={() => {}} error="Pick a day" /><TimePicker label="Time" value={time} onPick={setTime} /></div></Row>
        <Row name="File upload" wide><FileDrop kinds={['pdf', 'docx', 'txt', 'md']} files={files} onFiles={setFiles} /></Row>
      </Group>
      <Group id="choices" title="Choices">
        <Row name="Colours"><div className="w-full max-w-[420px]"><ThemePicker id="parts" /></div></Row>
        <Row name="Tabs and segments"><As state="Normal"><Segments label="Theme" value={theme} onPick={setTheme} options={[{ id: 'light', label: 'Light', icon: Sun }, { id: 'dark', label: 'Dark', icon: Moon }]} /></As><As state="Small"><Segments size="small" label="Theme, small" value={theme} onPick={setTheme} options={[{ id: 'light', label: 'Light' }, { id: 'dark', label: 'Dark' }]} /></As></Row>
        <Row name="Toggle"><As state="On or off"><Toggle label="Save history" on={on} onSet={setOn} /></As><As state="Disabled"><Toggle label="Not available" on={false} onSet={() => {}} disabled /></As></Row>
        <Row name="Slider" wide><div className="grid gap-6 md:grid-cols-2"><As state="Normal"><Slide label="How sure" value={size} onValue={setSize} unit="%" /></As><As state="Disabled"><Slide label="How sure, off" value={40} onValue={() => {}} unit="%" disabled /></As></div></Row>
        <Row name="Choice cards" wide><ChoiceCards label="Where to listen" value={card} onPick={setCard} options={[{ id: 'call', label: 'Computer sound', icon: Laptop, note: 'A call, a video, a lesson.' }, { id: 'mic', label: 'Microphone', icon: Mic, note: 'People in the room.' }, { id: 'none', label: 'Not available', icon: Mic, note: 'This one is disabled.', disabled: true }]} /></Row>
      </Group>
    </>
  )
}
