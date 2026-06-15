export type SSEEvent =
  | { type: 'status'; data: string }
  | { type: 'source'; data: { title: string; url: string } }
  | { type: 'partial'; data: string }
  | { type: 'final'; data: string }
  | { type: 'error'; data: string }
  | { type: 'done'; data: string }

export async function* generateArticleSSE(
  topic: string,
  requirements: string,
  signal?: AbortSignal
): AsyncGenerator<SSEEvent> {
  const response = await fetch('/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topic, requirements }),
    signal,
  })

  if (!response.ok) throw new Error(`HTTP ${response.status}`)

  const reader = response.body!.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''
    for (const line of lines) {
      if (!line.startsWith('data: ')) continue
      const payload = line.slice(6)
      if (payload === '[DONE]') {
        yield { type: 'done', data: '' }
        return
      }
      try {
        const event = JSON.parse(payload) as SSEEvent
        yield event
      } catch {
        // Skip malformed lines
      }
    }
  }
}
