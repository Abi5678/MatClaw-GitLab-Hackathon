import { Bell, MessageSquare, ChevronDown, Zap } from 'lucide-react'
import { useLocation } from 'react-router-dom'

const titles: Record<string, { title: string; sub: string }> = {
  '/app/control': { title: 'AI Agent Dashboard', sub: 'Control Plane' },
  '/app/memory':  { title: 'Memory & Vision Explorer', sub: 'Research History' },
}

export default function Topbar() {
  const loc = useLocation()
  const { title, sub } = titles[loc.pathname] ?? { title: 'MatClaw', sub: '' }

  return (
    <header className="topbar flex items-center justify-between px-5 py-3 bg-transparent">
      <div>
        <h1 className="text-lg font-semibold text-white">{title}</h1>
        {sub && (
          <div className="flex items-center gap-2 mt-0.5">
            <span className="badge-active flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 pulse-ring inline-block" />
              ACTIVE
            </span>
            <span className="text-xs text-zinc-400">Agent ID: <span className="text-zinc-200 mono">AA-234</span></span>
            <span className="text-xs text-zinc-400">Session: <span className="text-zinc-200 mono">Sim_Run_08</span></span>
            <span className="text-xs text-zinc-500">
              {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </span>
          </div>
        )}
      </div>

      <div className="flex items-center gap-3">
        {/* MATLAB brand */}
        <div className="flex items-center gap-1.5 mr-2">
          <div className="w-5 h-5 rounded flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #e05a00, #d4380d)' }}>
            <Zap size={11} className="text-white" />
          </div>
          <span className="text-sm font-bold text-orange-400">MATLAB</span>
        </div>

        <button className="relative p-2 rounded-lg hover:bg-white/5 transition-colors text-zinc-400 hover:text-zinc-200">
          <MessageSquare size={16} />
        </button>
        <button className="relative p-2 rounded-lg hover:bg-white/5 transition-colors text-zinc-400 hover:text-zinc-200">
          <Bell size={16} />
          <span className="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-red-500" />
        </button>

        {/* User */}
        <div className="flex items-center gap-2 pl-3 border-l border-white/10 cursor-pointer hover:opacity-80 transition-opacity">
          <div className="w-7 h-7 rounded-full bg-gradient-to-br from-cyan-400 to-purple-500 flex items-center justify-center text-xs font-bold text-white">A</div>
          <div className="text-xs">
            <div className="text-zinc-200 font-medium">Abishek</div>
            <div className="text-emerald-400 text-[10px]">● Active</div>
          </div>
          <ChevronDown size={12} className="text-zinc-500" />
        </div>
      </div>
    </header>
  )
}
