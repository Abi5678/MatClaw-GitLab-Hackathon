import { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Check, MoreHorizontal, Send, Mic } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer
} from 'recharts'
import { pidHistory, chatHistory, skills, telemetry, sparkData } from '../data/mock'
import MiniSparkline from '../components/MiniSparkline'

// ─── Agent Stepper ──────────────────────────────────────────────────────────
const STEPS = [
  { label: 'Research', sub: 'Reading memory + context' },
  { label: 'Plan',    sub: 'Pathfinding algorithm' },
  { label: 'Execute', sub: 'Controlling MATLAB kernel' },
]

// active: -1 = idle, 0/1/2 = active step, 3 = all done
function AgentStepper({ active }: { active: number }) {
  const idle = active === -1
  const allDone = active === 3

  return (
    <div className="space-y-1">
      {STEPS.map((s, i) => {
        const done = allDone || i < active
        const cur  = !idle && !allDone && i === active
        return (
          <motion.div
            key={s.label}
            className={`flex items-start gap-3 px-3 py-2.5 rounded-lg transition-all ${cur ? 'bg-white/5' : ''}`}
            animate={{ opacity: idle ? 0.35 : i > active && !allDone ? 0.45 : 1 }}
          >
            {/* dot / check */}
            <div className="mt-0.5 flex-shrink-0">
              {done ? (
                <div className="w-4 h-4 rounded-full bg-emerald-500 flex items-center justify-center">
                  <Check size={9} className="text-white" />
                </div>
              ) : cur ? (
                <div className="w-4 h-4 rounded-full border-2 border-emerald-400 relative">
                  <span className="absolute inset-0 rounded-full bg-emerald-400/30 pulse-ring" />
                </div>
              ) : (
                <div className="w-4 h-4 rounded-full border-2 border-zinc-700" />
              )}
            </div>
            <div>
              <div className={`text-sm font-medium ${
                idle ? 'text-zinc-600' :
                cur  ? 'text-white' :
                done ? 'text-emerald-400' :
                       'text-zinc-500'
              }`}>
                {s.label}
              </div>
              <div className="text-[11px] text-zinc-600 mt-0.5">{s.sub}</div>
            </div>
            {cur && (
              <span className="ml-auto">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block pulse-cyan" />
              </span>
            )}
          </motion.div>
        )
      })}
      {/* vertical connector line */}
      <div className="ml-5 -mt-1">
        <div className="w-px h-4 bg-zinc-700/50" />
      </div>
    </div>
  )
}

// ─── Skill pill ─────────────────────────────────────────────────────────────
function SkillPill({ skill, onToggle }: { skill: typeof skills[0]; onToggle: () => void }) {
  return (
    <button
      onClick={onToggle}
      className="flex items-center justify-between w-full px-3 py-2 rounded-lg transition-all text-left hover:bg-white/5"
      style={skill.active ? { border: `1px solid ${skill.color}22`, background: `${skill.color}08` } : { border: '1px solid rgba(255,255,255,0.05)' }}
    >
      <div className="flex items-center gap-2">
        <div className="w-6 h-6 rounded flex items-center justify-center text-xs"
          style={{ background: `${skill.color}22`, color: skill.color }}>
          ⚡
        </div>
        <span className="text-xs text-zinc-300">{skill.label}</span>
      </div>
      <div className="w-2 h-2 rounded-full flex-shrink-0"
        style={{ background: skill.active ? skill.color : '#3f3f46' }} />
    </button>
  )
}

// ─── Telemetry bar ──────────────────────────────────────────────────────────
function TelemetryBar() {
  return (
    <div className="grid grid-cols-4 gap-2 mt-2">
      {telemetry.map((t, i) => (
        <div key={t.label} className="glass-light px-3 py-2">
          <div className="text-[10px] text-zinc-500 mb-1">{t.label}</div>
          <div className="text-sm font-bold text-white mono">{t.value}</div>
          <div className={`text-[10px] mt-0.5 ${t.up ? 'text-emerald-400' : 'text-red-400'}`}>{t.trend}</div>
          <div className="mt-1.5">
            <MiniSparkline data={sparkData[i]} color={t.up ? '#10b981' : '#06b6d4'} height={24} />
          </div>
        </div>
      ))}
    </div>
  )
}

// ─── API base URL ────────────────────────────────────────────────────────────
const API = 'http://localhost:8000'

type FileDoctorData = {
  bugs_found?: string[]
  original_code?: string
  fixed_code?: string
  final_output?: number
  constraint?: number
  constraint_met?: boolean
  iterations?: number
  applied_to_source?: boolean
}

type Msg = {
  role: string
  text: string
  ts: string
  plotUrl?: string
  skill?: string
  skillData?: FileDoctorData | Record<string, unknown>
}

// ─── File Doctor Card ────────────────────────────────────────────────────────
function buildDiff(original: string, fixed: string): string {
  const o = original.split('\n')
  const f = fixed.split('\n')
  const lines: string[] = []
  const maxLen = Math.max(o.length, f.length)
  for (let i = 0; i < maxLen && lines.length < 20; i++) {
    const ol = o[i] ?? ''
    const fl = f[i] ?? ''
    if (ol !== fl) {
      if (ol) lines.push(`- ${ol}`)
      if (fl) lines.push(`+ ${fl}`)
    }
  }
  return lines.join('\n') || '(no textual diff)'
}

function FileDoctorCard({ data }: { data: FileDoctorData }) {
  const [bugsOpen, setBugsOpen] = useState(false)
  const [diffOpen, setDiffOpen] = useState(false)
  const met = data.constraint_met
  const hasConstraint = data.constraint !== undefined && data.final_output !== undefined

  return (
    <div className="mt-2 space-y-1.5 text-xs">
      {/* Output constraint badge */}
      {hasConstraint && (
        <div
          className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-mono font-semibold"
          style={{
            background: met ? 'rgba(16,185,129,0.12)' : 'rgba(239,68,68,0.12)',
            border: `1px solid ${met ? '#10b98144' : '#ef444444'}`,
            color: met ? '#10b981' : '#ef4444',
          }}
        >
          <span>Output: {data.final_output?.toFixed(2)} {met ? '✅' : '❌'}</span>
          <span className="text-zinc-400 font-normal">(constraint: &lt; {data.constraint})</span>
          {data.iterations != null && data.iterations > 0 && (
            <span className="ml-auto text-zinc-400 font-normal">{data.iterations} Kp reduction(s)</span>
          )}
        </div>
      )}

      {/* Bugs collapsible */}
      {data.bugs_found && data.bugs_found.length > 0 && (
        <div>
          <button
            onClick={() => setBugsOpen(o => !o)}
            className="flex items-center gap-1 text-zinc-400 hover:text-zinc-200 transition-colors"
          >
            <span>{bugsOpen ? '▼' : '▶'}</span>
            <span>Bugs found ({data.bugs_found.length})</span>
          </button>
          {bugsOpen && (
            <ul className="mt-1 ml-4 space-y-0.5 text-zinc-300">
              {data.bugs_found.map((b, i) => (
                <li key={i} className="leading-snug">• {b}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Before/after diff collapsible */}
      {data.fixed_code && data.original_code && (
        <div>
          <button
            onClick={() => setDiffOpen(o => !o)}
            className="flex items-center gap-1 text-zinc-400 hover:text-zinc-200 transition-colors"
          >
            <span>{diffOpen ? '▼' : '▶'}</span>
            <span>View fix diff</span>
          </button>
          {diffOpen && (
            <pre
              className="mt-1 p-2 rounded-lg text-[10px] overflow-x-auto leading-relaxed"
              style={{ background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(255,255,255,0.07)' }}
            >
              <code style={{ whiteSpace: 'pre' }}>
                {buildDiff(data.original_code, data.fixed_code)}
              </code>
            </pre>
          )}
        </div>
      )}
    </div>
  )
}

// ─── Chat ───────────────────────────────────────────────────────────────────
type LabProps = {
  onAgentStart: () => void
  onAgentStep: (s: number) => void
  onAgentDone: () => void
}

function ConversationalLab({ onAgentStart, onAgentStep, onAgentDone }: LabProps) {
  const [msgs, setMsgs] = useState<Msg[]>(chatHistory)
  const [input, setInput] = useState('')
  const [typing, setTyping] = useState(false)
  const [apiOnline, setApiOnline] = useState(false)
  const endRef = useRef<HTMLDivElement>(null)
  const stepTimers = useRef<ReturnType<typeof setTimeout>[]>([])

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, typing])

  // Check if API is online on mount
  useEffect(() => {
    fetch(`${API}/api/status`).then(() => setApiOnline(true)).catch(() => setApiOnline(false))
  }, [])

  const ts = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

  // Kick off Research→Plan→Execute progression tied to a real in-flight request
  const startStepProgression = () => {
    // Clear any leftover timers from a previous run
    stepTimers.current.forEach(clearTimeout)
    stepTimers.current = []
    onAgentStart()                                              // → Research (step 0)
    stepTimers.current.push(setTimeout(() => onAgentStep(1), 1400))  // → Plan
    stepTimers.current.push(setTimeout(() => onAgentStep(2), 2800))  // → Execute
  }

  const finishStepProgression = () => {
    stepTimers.current.forEach(clearTimeout)
    stepTimers.current = []
    onAgentDone()
  }

  const send = async () => {
    if (!input.trim() || typing) return
    const text = input.trim()
    setMsgs(m => [...m, { role: 'user', text, ts: ts() }])
    setInput('')
    setTyping(true)
    startStepProgression()

    if (!apiOnline) {
      // fallback mock
      setTimeout(() => {
        setTyping(false)
        finishStepProgression()
        setMsgs(m => [...m, {
          role: 'ai',
          text: '⚙️ Processing with NVIDIA Nemotron...\n✅ RPI loop complete. Research → Plan → Execute ran in 1.2s.\n\n⚠️ API offline — start the FastAPI server to get live results.',
          ts: ts(),
        }])
      }, 1200)
      return
    }

    try {
      const res = await fetch(`${API}/api/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      })
      const data = await res.json()
      setTyping(false)
      finishStepProgression()

      const plotUrl = data.plot_url ? `${API}${data.plot_url}` : undefined
      const icon = data.success ? '✅' : '❌'
      const skillLabel = data.skill?.replace(/_/g, ' ').replace(/\b\w/g, (c: string) => c.toUpperCase())
      // Server already enriches message per skill — just display it
      let responseText = `${icon} **${skillLabel}** · RPI complete\n\n${data.message}`
      if (data.error && !data.success) {
        responseText += `\n\n⚠️ ${data.error}`
      }

      setMsgs(m => [...m, {
        role: 'ai',
        text: responseText,
        ts: ts(),
        plotUrl,
        skill: data.skill,
        skillData: data.data ?? {},
      }])
    } catch (err) {
      setTyping(false)
      finishStepProgression()
      setMsgs(m => [...m, { role: 'ai', text: `❌ API error: ${err}`, ts: ts() }])
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* API status bar */}
      <div className="px-3 pb-1 flex items-center gap-2">
        <span className={`w-1.5 h-1.5 rounded-full ${apiOnline ? 'bg-emerald-400' : 'bg-red-400'}`} />
        <span className="text-[10px] text-zinc-500">{apiOnline ? 'API connected — live MATLAB' : 'API offline — mock mode'}</span>
      </div>

      {/* Search bar */}
      <div className="px-3 pb-2">
        <input className="chat-input w-full text-xs px-3 py-1.5" placeholder="🔍 Search conversation..." readOnly />
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-3 space-y-3 pb-2" style={{ minHeight: 0 }}>
        <AnimatePresence initial={false}>
          {msgs.map((m, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex gap-2 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}
            >
              <div className={`w-7 h-7 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-bold ${
                m.role === 'user'
                  ? 'bg-gradient-to-br from-cyan-400 to-purple-500 text-white'
                  : 'bg-gradient-to-br from-emerald-500 to-cyan-500 text-white'
              }`}>
                {m.role === 'user' ? 'A' : '🤖'}
              </div>
              <div className={`max-w-[80%] ${m.role === 'user' ? 'items-end' : 'items-start'} flex flex-col gap-0.5`}>
                <span className="text-[10px] text-zinc-500">{m.role === 'user' ? 'You' : 'MatClaw AI'}</span>
                <div className={`px-3 py-2 rounded-xl text-xs leading-relaxed ${
                  m.role === 'user' ? 'text-white rounded-tr-sm' : 'text-zinc-200 rounded-tl-sm border-l-2'
                }`}
                  style={m.role === 'user'
                    ? { background: 'rgba(6,182,212,0.15)', border: '1px solid rgba(6,182,212,0.2)' }
                    : { background: 'rgba(20,30,50,0.8)', border: '1px solid rgba(255,255,255,0.07)', borderLeftColor: '#a855f7' }
                  }
                >
                  {m.role === 'ai' ? (
                    <ReactMarkdown
                      components={{
                        p: ({ children }) => <p className="mb-1 last:mb-0">{children}</p>,
                        strong: ({ children }) => <strong className="text-cyan-300 font-semibold">{children}</strong>,
                        em: ({ children }) => <em className="text-purple-300">{children}</em>,
                        code: ({ children }) => <code className="mono text-emerald-300 bg-white/10 px-1 rounded">{children}</code>,
                      }}
                    >
                      {m.text}
                    </ReactMarkdown>
                  ) : (
                    <span>{m.text}</span>
                  )}
                </div>
                {/* File Doctor interactive card */}
                {m.role === 'ai' && m.skill === 'file_doctor' && m.skillData && (
                  <FileDoctorCard data={m.skillData as FileDoctorData} />
                )}
                {/* Plot image inline */}
                {m.plotUrl && (
                  <motion.img
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    src={m.plotUrl}
                    alt="MATLAB plot"
                    className="mt-2 rounded-xl max-w-full"
                    style={{ border: '1px solid rgba(6,182,212,0.2)', maxHeight: 220 }}
                  />
                )}
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {typing && (
          <div className="flex gap-2 items-end">
            <div className="w-7 h-7 rounded-full bg-gradient-to-br from-emerald-500 to-cyan-500 flex items-center justify-center text-xs">🤖</div>
            <div className="px-3 py-2 rounded-xl rounded-tl-sm text-xs flex gap-1 items-center"
              style={{ background: 'rgba(20,30,50,0.8)', border: '1px solid rgba(255,255,255,0.07)' }}>
              {[0,1,2].map(j => (
                <motion.div key={j} className="w-1.5 h-1.5 rounded-full bg-zinc-400"
                  animate={{ y: [0, -4, 0] }}
                  transition={{ repeat: Infinity, duration: 0.8, delay: j * 0.15 }} />
              ))}
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input */}
      <div className="px-3 pt-2 border-t border-white/5">
        <div className="flex gap-2 items-center">
          <input
            className="chat-input flex-1 text-xs px-3 py-2"
            placeholder="e.g. analyze signal wave_test · review pid_eval.m · audit workspace"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && send()}
          />
          <button onClick={send}
            className="w-8 h-8 rounded-lg flex items-center justify-center transition-all hover:scale-105"
            style={{ background: 'linear-gradient(135deg, #06b6d4, #a855f7)' }}>
            <Send size={13} className="text-white" />
          </button>
          <button className="w-8 h-8 rounded-lg flex items-center justify-center text-zinc-400 hover:text-zinc-200 hover:bg-white/5 transition-all border border-white/08">
            <Mic size={13} />
          </button>
        </div>
      </div>
    </div>
  )
}

// ─── Custom Tooltip ──────────────────────────────────────────────────────────
function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null
  return (
    <div className="glass px-3 py-2 text-xs">
      <div className="text-zinc-400 mb-1">Iteration {label}</div>
      {payload.map((p: any) => (
        <div key={p.dataKey} style={{ color: p.color }}>
          {p.name}: <span className="font-bold mono">{p.value.toFixed(2)}{p.name === 'Overshoot' ? '%' : 's'}</span>
        </div>
      ))}
    </div>
  )
}

// ─── 3D visualiser placeholder ───────────────────────────────────────────────
function AgentVisualizer() {
  return (
    <div className="relative rounded-xl overflow-hidden" style={{ height: 260, background: 'rgba(8,14,28,0.8)', border: '1px solid rgba(255,255,255,0.06)' }}>
      {/* Grid lines */}
      <svg className="absolute inset-0 w-full h-full opacity-20" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse">
            <path d="M 30 0 L 0 0 0 30" fill="none" stroke="#06b6d4" strokeWidth="0.4"/>
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#grid)" />
      </svg>
      {/* Chart */}
      <div className="absolute inset-0 px-2 pt-6 pb-2">
        <div className="text-xs text-zinc-400 px-2 mb-1 font-medium">PID Convergence — Rise Time & Overshoot</div>
        <ResponsiveContainer width="100%" height="85%">
          <LineChart data={pidHistory} margin={{ top: 4, right: 16, bottom: 0, left: -10 }}>
            <CartesianGrid strokeDasharray="2 4" stroke="rgba(255,255,255,0.05)" />
            <XAxis dataKey="iter" tick={{ fill: '#52525b', fontSize: 10 }} axisLine={false} tickLine={false} label={{ value: 'Iteration', position: 'insideBottom', fill: '#52525b', fontSize: 10 }} />
            <YAxis yAxisId="left" tick={{ fill: '#52525b', fontSize: 10 }} axisLine={false} tickLine={false} />
            <YAxis yAxisId="right" orientation="right" tick={{ fill: '#52525b', fontSize: 10 }} axisLine={false} tickLine={false} />
            <Tooltip content={<CustomTooltip />} />
            <Line yAxisId="left" type="monotone" dataKey="rise" name="Rise Time" stroke="#06b6d4" strokeWidth={2} dot={{ fill: '#06b6d4', r: 3 }} />
            <Line yAxisId="right" type="monotone" dataKey="overshoot" name="Overshoot" stroke="#a855f7" strokeWidth={2} dot={{ fill: '#a855f7', r: 3 }} strokeDasharray="4 2" />
          </LineChart>
        </ResponsiveContainer>
      </div>
      {/* Legend */}
      <div className="absolute top-2 right-3 flex gap-3 text-[10px]">
        <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-cyan-400 inline-block" />Rise Time</span>
        <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-purple-400 inline-block border-t-2 border-dashed" />Overshoot</span>
      </div>
      {/* Coordinates */}
      <div className="absolute bottom-3 left-4 mono text-xs text-cyan-400 space-y-0.5">
        <div>x: <span className="text-white">12.5</span></div>
        <div>y: <span className="text-white">-4.8</span></div>
        <div>z: <span className="text-white">2.1</span></div>
      </div>
      {/* Live metrics */}
      <div className="absolute bottom-3 right-3 text-right space-y-0.5">
        {[['Graph:', '92%', '#06b6d4'],['Graph:', '12.1', '#10b981'],['Metric:', '0.3', '#a855f7'],['Current:', '32 ms', '#f59e0b']].map(([k,v,c]) => (
          <div key={k} className="text-[10px] flex items-center gap-1.5 justify-end">
            <span className="text-zinc-500">{k}</span>
            <span style={{ color: c as string }} className="mono font-medium">{v}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

// ─── Main Page ───────────────────────────────────────────────────────────────
export default function ControlPlane() {
  // -1 = idle (all grey), 0/1/2 = active step, 3 = all done
  const [agentStep, setAgentStep] = useState(-1)
  const [skillList, setSkillList] = useState(skills)

  // Called by ConversationalLab when a request starts / progresses / finishes
  const handleAgentStart = () => setAgentStep(0)
  const handleAgentStep  = (s: number) => setAgentStep(s)
  const handleAgentDone  = () => {
    setAgentStep(3)
    // Show "all done" briefly then go idle
    setTimeout(() => setAgentStep(-1), 2500)
  }

  const toggleSkill = (i: number) =>
    setSkillList(sl => sl.map((s, j) => j === i ? { ...s, active: !s.active } : s))

  return (
    <div className="flex gap-3 h-full" style={{ minHeight: 0 }}>

      {/* ── Left column ── */}
      <div className="w-56 flex-shrink-0 flex flex-col gap-3" style={{ minWidth: 200 }}>
        {/* Agent Activity */}
        <div className="glass p-3 flex-shrink-0">
          <div className="text-xs font-semibold text-zinc-300 mb-3 uppercase tracking-wider">Agent Activity</div>
          <AgentStepper active={agentStep} />
        </div>

        {/* Skills */}
        <div className="glass p-3 flex-1 overflow-y-auto">
          <div className="text-xs font-semibold text-zinc-300 mb-2.5 uppercase tracking-wider">Skills</div>
          <div className="space-y-1.5">
            {skillList.map((s, i) => (
              <SkillPill key={s.name} skill={s} onToggle={() => toggleSkill(i)} />
            ))}
          </div>
        </div>
      </div>

      {/* ── Center column ── */}
      <div className="flex-1 flex flex-col gap-3" style={{ minWidth: 0 }}>
        <div className="glass p-4 flex-1 flex flex-col gap-3">
          <div className="flex items-center justify-between flex-shrink-0">
            <h2 className="text-sm font-semibold text-white">Agent Visualizer</h2>
            <button className="text-zinc-500 hover:text-zinc-300 transition-colors">
              <MoreHorizontal size={16} />
            </button>
          </div>
          <AgentVisualizer />
          <TelemetryBar />
        </div>
      </div>

      {/* ── Right column ── */}
      <div className="w-72 flex-shrink-0">
        <div className="glass p-3 h-full flex flex-col">
          <div className="flex items-center justify-between mb-3 flex-shrink-0">
            <h2 className="text-sm font-semibold text-white">Conversational Lab</h2>
            <button className="text-zinc-500 hover:text-zinc-300"><MoreHorizontal size={15} /></button>
          </div>
          <div className="flex-1 flex flex-col" style={{ minHeight: 0 }}>
            <ConversationalLab
              onAgentStart={handleAgentStart}
              onAgentStep={handleAgentStep}
              onAgentDone={handleAgentDone}
            />
          </div>
        </div>
      </div>

    </div>
  )
}
