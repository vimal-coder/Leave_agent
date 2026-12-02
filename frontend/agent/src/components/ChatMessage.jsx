// Turns **bold** into <strong> (agent replies use simple markdown)
function inline(text) {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
    part.startsWith('**') && part.endsWith('**') ? <strong key={i}>{part.slice(2, -2)}</strong> : part,
  )
}

// Renders lines, with "- " / "* " lines as bullet points
function Formatted({ text }) {
  return (
    <div className="space-y-1">
      {text.split('\n').map((line, i) => {
        const bullet = line.match(/^\s*[-*]\s+(.*)/)
        if (bullet) {
          return (
            <div key={i} className="flex gap-2 pl-1">
              <span className="text-slate-400">•</span>
              <span>{inline(bullet[1])}</span>
            </div>
          )
        }
        return line.trim() ? <p key={i}>{inline(line)}</p> : <div key={i} className="h-1" />
      })}
    </div>
  )
}

function BotAvatar() {
  return (
    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-xs font-bold text-white">
      AI
    </div>
  )
}

export function TypingIndicator() {
  return (
    <div className="flex items-end gap-2">
      <BotAvatar />
      <div className="flex items-center gap-1 rounded-2xl rounded-bl-sm bg-white px-4 py-3.5 shadow-sm ring-1 ring-slate-200">
        <span className="typing-dot h-2 w-2 rounded-full bg-slate-400" />
        <span className="typing-dot h-2 w-2 rounded-full bg-slate-400" />
        <span className="typing-dot h-2 w-2 rounded-full bg-slate-400" />
      </div>
    </div>
  )
}

export default function ChatMessage({ message }) {
  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-2.5 text-sm text-white shadow-sm sm:max-w-[70%]">
          {message.text}
        </div>
      </div>
    )
  }

  return (
    <div className="flex items-end gap-2">
      <BotAvatar />
      <div
        className={`max-w-[85%] rounded-2xl rounded-bl-sm px-4 py-2.5 text-sm leading-relaxed shadow-sm ring-1 sm:max-w-[70%] ${
          message.error ? 'bg-rose-50 text-rose-800 ring-rose-200' : 'bg-white text-slate-800 ring-slate-200'
        }`}
      >
        <Formatted text={message.text} />
      </div>
    </div>
  )
}
