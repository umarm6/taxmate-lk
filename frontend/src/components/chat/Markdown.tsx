// A very small Markdown renderer for chat replies: paragraphs, bullet/numbered lists,
// **bold** and `code`. (For full Markdown, swap in the react-markdown package.)

import type { ReactNode } from 'react'

function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) return <strong key={i}>{part.slice(2, -2)}</strong>
    if (part.startsWith('`') && part.endsWith('`')) return <code key={i} className="rounded bg-ink-100 px-1">{part.slice(1, -1)}</code>
    return part
  })
}

export function Markdown({ text }: { text: string }) {
  const blocks = text.trim().split(/\n{2,}/)
  return (
    <div className="space-y-2">
      {blocks.map((block, i) => {
        const lines = block.split('\n')
        if (lines.every((l) => /^\s*([-*•]|\d+\.)\s+/.test(l))) {
          const ordered = /^\s*\d+\./.test(lines[0])
          const items = lines.map((l, j) => <li key={j}>{inline(l.replace(/^\s*([-*•]|\d+\.)\s+/, ''))}</li>)
          return ordered
            ? <ol key={i} className="list-decimal space-y-1 pl-5">{items}</ol>
            : <ul key={i} className="list-disc space-y-1 pl-5">{items}</ul>
        }
        return <p key={i} className="whitespace-pre-wrap">{inline(block.replace(/^#+\s*/gm, ''))}</p>
      })}
    </div>
  )
}
