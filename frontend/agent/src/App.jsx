import { useEffect, useRef, useState } from 'react'
import { chat } from './api.js'
import ChatInput from './components/ChatInput.jsx'
import ChatMessage, { TypingIndicator } from './components/ChatMessage.jsx'

let nextId = 1
const newThreadId = () => crypto.randomUUID()

export default function App() {
  const [messages, setMessages] = useState([])
  const [busy, setBusy] = useState(false)
  const [input, setInput] = useState('')
  const [threadId, setThreadId] = useState(newThreadId)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, busy])

  const add = (message) => setMessages((prev) => [...prev, { id: nextId++, ...message }])

  const send = async (text) => {
    setInput('')
    add({ role: 'user', text })
    setBusy(true)
    try {
      const { reply } = await chat(text, threadId)
      add({ role: 'bot', text: reply })
    } catch (err) {
      add({ role: 'bot', text: `Sorry, something went wrong: ${err.message}`, error: true })
    } finally {
      setBusy(false)
    }
  }

  const newChat = () => {
    setMessages([])
    setThreadId(newThreadId())
  }

  return (
    <div className="flex h-dvh flex-col bg-slate-100 text-slate-800">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-5 w-5">
                <rect x="3" y="4" width="18" height="17" rx="2" />
                <path d="M3 9h18M8 2v4M16 2v4M9 15l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <div>
              <h1 className="text-base font-semibold">Leave Assistant</h1>
              <p className="text-xs text-slate-500">Check balances and apply for leave</p>
            </div>
          </div>
          {messages.length > 0 && (
            <button
              type="button"
              onClick={newChat}
              disabled={busy}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100 disabled:opacity-50"
            >
              New chat
            </button>
          )}
        </div>
      </header>

      {/* Messages */}
      <main className="flex-1 overflow-y-auto px-4 py-6">
        <div className="mx-auto flex max-w-3xl flex-col gap-4">
          {messages.length === 0 && (
            <div className="mt-10 text-center sm:mt-20">
              <h2 className="text-xl font-semibold text-slate-700">How can I help with your leave?</h2>
              <p className="mt-1 text-sm text-slate-500">Ask for a leave balance, or apply with type, dates and reason.</p>
            </div>
          )}
          {messages.map((m) => (
            <ChatMessage key={m.id} message={m} />
          ))}
          {busy && <TypingIndicator />}
          <div ref={bottomRef} />
        </div>
      </main>

      {/* Chat input */}
      <footer className="bg-slate-100 px-4 pb-4 pt-2">
        <div className="mx-auto max-w-3xl">
          <ChatInput value={input} onChange={setInput} onSend={send} disabled={busy} />
        </div>
      </footer>
    </div>
  )
}
