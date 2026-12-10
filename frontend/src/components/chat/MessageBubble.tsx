// One chat message. Assistant messages show which agent answered and which tools it used.

import { BookOpen, Calculator, NotebookPen, Wrench } from 'lucide-react'
import type { AgentName } from '../../types'
import { Badge, cx } from '../ui'
import { Markdown } from './Markdown'

export const AGENT_INFO: Record<AgentName, { label: string; icon: typeof Calculator }> = {
  calculator: { label: 'Calculator', icon: Calculator },
  rules: { label: 'Tax rules', icon: BookOpen },
  bookkeeper: { label: 'Bookkeeper', icon: NotebookPen },
}

export function AgentBadge({ agent }: { agent: AgentName }) {
  const { label, icon: Icon } = AGENT_INFO[agent]
  return <Badge tone="brand"><Icon className="size-3" /> {label}</Badge>
}

export function MessageBubble({ role, content, agent, tools, streaming }: {
  role: 'user' | 'assistant'
  content: string
  agent?: AgentName | null
  tools?: string[]
  streaming?: boolean
}) {
  const isUser = role === 'user'
  return (
    <div className={cx('flex', isUser ? 'justify-end' : 'justify-start')}>
      <div className={cx('max-w-[85%] space-y-2', isUser && 'text-right')}>
        {!isUser && (agent || tools?.length) ? (
          <div className="flex flex-wrap items-center gap-1.5">
            {agent && <AgentBadge agent={agent} />}
            {tools?.map((t, i) => <Badge key={i}><Wrench className="size-3" /> {t}</Badge>)}
          </div>
        ) : null}
        <div className={cx(
          'inline-block rounded-2xl px-4 py-3 text-left text-[15px] leading-relaxed',
          isUser ? 'rounded-br-md bg-brand-700 text-white' : 'rounded-bl-md border border-ink-100 bg-white',
        )}>
          {isUser ? <p className="whitespace-pre-wrap">{content}</p> : <Markdown text={content} />}
          {streaming && <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse rounded-sm bg-brand-500 align-middle" />}
        </div>
      </div>
    </div>
  )
}
