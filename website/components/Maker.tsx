import type { IconType } from '@/components/icons'

const mark = (file: string): IconType => function Mark({ size = 16 }) {
  const side = Number(size) + 6
  // Always on white, so the marks keep their own colours in the dark.
  return <span aria-hidden className="grid shrink-0 place-items-center rounded-[7px] border border-line bg-white" style={{ width: side, height: side }}><img src={`/makers/${file}.svg`} alt="" width={side - 8} height={side - 8} /></span>
}
/** The providers' own marks. They show whose key is meant and nothing more. */
export const MAKERS: Record<string, IconType> = { Groq: mark('groq'), 'Google Gemini': mark('gemini'), OpenAI: mark('openai'), Claude: mark('claude'), DeepSeek: mark('deepseek'), OpenRouter: mark('openrouter'), Ollama: mark('ollama') }
