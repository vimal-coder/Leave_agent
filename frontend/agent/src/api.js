// In development Vite proxies /api to the FastAPI backend (http://127.0.0.1:8000).
const BASE = import.meta.env.VITE_API_URL ?? ''

export async function chat(message, threadId) {
  const res = await fetch(`${BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, thread_id: threadId }),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join(', ') : data.detail
    throw new Error(detail || `Request failed (${res.status})`)
  }
  return data // { reply, thread_id }
}
