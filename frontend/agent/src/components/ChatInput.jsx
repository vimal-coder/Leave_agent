import { useEffect, useRef } from 'react'

export default function ChatInput({ value, onChange, onSend, disabled }) {
  const inputRef = useRef(null)

  // Focus the input on load and again after the agent replies
  useEffect(() => {
    if (!disabled) inputRef.current?.focus()
  }, [disabled])

  const send = () => {
    const text = value.trim()
    if (text && !disabled) onSend(text)
  }

  return (
    <div className="flex items-end gap-2 rounded-2xl border border-slate-300 bg-white p-1.5 shadow-sm focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-100">
      <textarea
        ref={inputRef}
        rows={1}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            send()
          }
        }}
        placeholder="Ask about leave balance or apply for leave…"
        disabled={disabled}
        className="max-h-40 min-h-[40px] flex-1 resize-none bg-transparent px-3 py-2 text-sm outline-none [field-sizing:content] disabled:opacity-60"
        aria-label="Message"
      />
      <button
        type="button"
        onClick={send}
        disabled={disabled || !value.trim()}
        className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-40"
        aria-label="Send"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-5 w-5">
          <path d="M5 12h14M13 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    </div>
  )
}
