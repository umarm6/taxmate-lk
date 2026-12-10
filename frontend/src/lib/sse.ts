// Read a Server-Sent Events stream from a POST request.
// (The browser's EventSource only supports GET and can't send our Authorization header,
//  so we use fetch() and read the response body chunk by chunk.)

import type { ChatEvent } from '../types'
import { authHeaders, readError } from './api'

export async function streamChat(
  conversationId: number,
  content: string,
  onEvent: (e: ChatEvent) => void,
  signal?: AbortSignal,
) {
  const res = await fetch(`/api/chat/conversations/${conversationId}/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ content }),
    signal,
  })
  if (!res.ok || !res.body) {
    onEvent({ type: 'error', detail: await readError(res) })
    return
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    // Events are separated by a blank line. Keep any half-received event in the buffer.
    const events = buffer.split('\n\n')
    buffer = events.pop() ?? ''
    for (const raw of events) {
      const line = raw.split('\n').find((l) => l.startsWith('data: '))
      if (line) onEvent(JSON.parse(line.slice(6)) as ChatEvent)
    }
  }
}
