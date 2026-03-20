import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, Bot } from 'lucide-react'

export interface ChatMessage {
  role: 'user' | 'ai'
  text: string
  ts: string
}

interface AgentChatProps {
  messages: ChatMessage[]
  onSend: (text: string) => void
  isTyping?: boolean
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1 px-3 py-2">
      {[0, 1, 2].map((i) => (
        <motion.span
          key={i}
          className="w-1.5 h-1.5 rounded-full"
          style={{ background: '#a855f7' }}
          animate={{ opacity: [0.3, 1, 0.3], y: [0, -3, 0] }}
          transition={{ duration: 0.9, repeat: Infinity, delay: i * 0.15, ease: 'easeInOut' }}
        />
      ))}
    </div>
  )
}

export default function AgentChat({ messages, onSend, isTyping = false }: AgentChatProps) {
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isTyping])

  const handleSend = () => {
    const trimmed = input.trim()
    if (!trimmed) return
    onSend(trimmed)
    setInput('')
  }

  const handleKey = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex flex-col h-full min-h-0">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto flex flex-col gap-3 pr-1" style={{ minHeight: 0 }}>
        <AnimatePresence initial={false}>
          {messages.map((msg, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
              className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
            >
              {msg.role === 'ai' && (
                <div className="flex items-center gap-1.5 mb-1">
                  <Bot size={11} style={{ color: '#a855f7' }} />
                  <span className="text-xs font-medium" style={{ color: '#a855f7' }}>
                    MatClaw Architect
                  </span>
                </div>
              )}
              <div
                className="max-w-[85%] px-3 py-2.5 rounded-2xl text-xs leading-relaxed"
                style={
                  msg.role === 'user'
                    ? {
                        background: 'rgba(6,182,212,0.12)',
                        border: '1px solid rgba(6,182,212,0.2)',
                        color: '#e4e4e7',
                        borderBottomRightRadius: 4,
                      }
                    : {
                        background: 'rgba(24,24,28,0.9)',
                        border: '1px solid rgba(255,255,255,0.06)',
                        borderLeft: '2px solid rgba(168,85,247,0.5)',
                        color: '#d4d4d8',
                        borderBottomLeftRadius: 4,
                      }
                }
              >
                {msg.text.split('\n').map((line, i) => (
                  <span key={i}>
                    {line}
                    {i < msg.text.split('\n').length - 1 && <br />}
                  </span>
                ))}
              </div>
              <span className="text-xs mt-0.5" style={{ color: '#3f3f46' }}>
                {msg.ts}
              </span>
            </motion.div>
          ))}
        </AnimatePresence>

        {/* Typing indicator */}
        <AnimatePresence>
          {isTyping && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 8 }}
              className="flex flex-col items-start"
            >
              <div className="flex items-center gap-1.5 mb-1">
                <Bot size={11} style={{ color: '#a855f7' }} />
                <span className="text-xs font-medium" style={{ color: '#a855f7' }}>
                  MatClaw Architect
                </span>
              </div>
              <div
                className="rounded-2xl"
                style={{
                  background: 'rgba(24,24,28,0.9)',
                  border: '1px solid rgba(255,255,255,0.06)',
                  borderLeft: '2px solid rgba(168,85,247,0.5)',
                }}
              >
                <TypingIndicator />
              </div>
              <span className="text-xs mt-0.5" style={{ color: '#3f3f46' }}>
                Processing...
              </span>
            </motion.div>
          )}
        </AnimatePresence>

        <div ref={bottomRef} />
      </div>

      {/* Input bar */}
      <div
        className="mt-3 flex gap-2 items-center rounded-xl px-3 py-2"
        style={{
          background: 'rgba(14,14,18,0.8)',
          border: '1px solid rgba(255,255,255,0.07)',
        }}
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Send a command..."
          className="flex-1 bg-transparent text-xs outline-none placeholder:text-zinc-600"
          style={{ color: '#e4e4e7' }}
        />
        <button
          onClick={handleSend}
          disabled={!input.trim()}
          className="w-7 h-7 rounded-lg flex items-center justify-center transition-all duration-150 shrink-0"
          style={{
            background: input.trim()
              ? 'linear-gradient(135deg, #06b6d4, #0284c7)'
              : 'rgba(255,255,255,0.05)',
            boxShadow: input.trim() ? '0 0 14px rgba(6,182,212,0.35)' : 'none',
            cursor: input.trim() ? 'pointer' : 'not-allowed',
          }}
        >
          <Send size={13} color={input.trim() ? '#fff' : '#52525b'} />
        </button>
      </div>
    </div>
  )
}
