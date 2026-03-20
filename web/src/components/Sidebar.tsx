import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Brain, FolderOpen, Eye, BarChart2, Settings, ChevronLeft, ChevronRight, GitlabIcon } from 'lucide-react'
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

const nav = [
  { to: '/app/control', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '#', icon: FolderOpen, label: 'Projects', badge: null },
  { to: '/app/memory', icon: Brain, label: 'Research History', badge: 'Active' },
  { to: '#', icon: Eye, label: 'Skill Repository' },
  { to: '#', icon: Eye, label: 'Vision Gallery' },
  { to: '#', icon: BarChart2, label: 'Analytics' },
]

export default function Sidebar() {
  const [collapsed, setCollapsed] = useState(false)

  return (
    <motion.aside
      animate={{ width: collapsed ? 60 : 220 }}
      transition={{ type: 'spring', stiffness: 300, damping: 30 }}
      className="sidebar flex flex-col relative z-10 overflow-hidden"
      style={{ minWidth: collapsed ? 60 : 220 }}
    >
      {/* Logo */}
      <div className="flex items-center gap-2.5 px-3.5 py-4 border-b border-white/5">
        <div className="w-8 h-8 rounded-lg flex-shrink-0 flex items-center justify-center"
          style={{ background: 'linear-gradient(135deg, #06b6d4, #a855f7)' }}>
          <span className="text-white font-black text-sm">M</span>
        </div>
        <AnimatePresence>
          {!collapsed && (
            <motion.span
              initial={{ opacity: 0, width: 0 }}
              animate={{ opacity: 1, width: 'auto' }}
              exit={{ opacity: 0, width: 0 }}
              className="font-bold text-white text-sm whitespace-nowrap overflow-hidden"
            >
              MatClaw
            </motion.span>
          )}
        </AnimatePresence>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-2 py-3 space-y-0.5 overflow-hidden">
        {nav.map(({ to, icon: Icon, label, badge }) => (
          <NavLink
            key={label}
            to={to}
            className={({ isActive }) =>
              `nav-link flex items-center gap-2.5 px-2.5 py-2 text-sm ${isActive && to !== '#' ? 'active' : 'text-zinc-400'}`
            }
          >
            <Icon size={16} className="flex-shrink-0" />
            <AnimatePresence>
              {!collapsed && (
                <motion.span
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="whitespace-nowrap overflow-hidden flex-1 flex items-center justify-between"
                >
                  {label}
                  {badge && <span className="badge-active ml-1">{badge}</span>}
                </motion.span>
              )}
            </AnimatePresence>
          </NavLink>
        ))}
      </nav>

      {/* Bottom */}
      <div className="px-2 py-3 border-t border-white/5 space-y-1">
        {/* GitLab link */}
        <a
          href="https://gitlab.com/matclaw1/matclaw"
          target="_blank"
          rel="noopener noreferrer"
          className="nav-link flex items-center gap-2.5 px-2.5 py-2 text-sm text-zinc-400"
        >
          <GitlabIcon size={16} className="flex-shrink-0 text-orange-400" />
          <AnimatePresence>
            {!collapsed && (
              <motion.span initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="whitespace-nowrap text-xs">
                GitLab Repo
              </motion.span>
            )}
          </AnimatePresence>
        </a>

        {/* Settings */}
        <button className="nav-link w-full flex items-center gap-2.5 px-2.5 py-2 text-sm text-zinc-400">
          <Settings size={16} className="flex-shrink-0" />
          <AnimatePresence>
            {!collapsed && (
              <motion.span initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="whitespace-nowrap text-xs">
                Settings
              </motion.span>
            )}
          </AnimatePresence>
        </button>

        {/* MATLAB live indicator */}
        <div className="flex items-center gap-2 px-2.5 py-2">
          <span className="w-2 h-2 rounded-full bg-emerald-400 flex-shrink-0 pulse-ring" />
          <AnimatePresence>
            {!collapsed && (
              <motion.span initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-xs text-emerald-400 whitespace-nowrap">
                MATLAB Live
              </motion.span>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="absolute top-4 -right-3 w-6 h-6 rounded-full bg-zinc-800 border border-white/10 flex items-center justify-center text-zinc-400 hover:text-white hover:bg-zinc-700 transition-colors z-20"
      >
        {collapsed ? <ChevronRight size={11} /> : <ChevronLeft size={11} />}
      </button>
    </motion.aside>
  )
}
