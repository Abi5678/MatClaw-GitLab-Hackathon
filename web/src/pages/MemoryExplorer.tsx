import { useState } from 'react'
import { motion } from 'framer-motion'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts'
import GlassCard from '../components/GlassCard'
import GlowingBadge from '../components/GlowingBadge'
import { runs, visionArtifacts, memoryUsage } from '../data/mock'
import { Eye } from 'lucide-react'

function MemoryTooltip({ active, payload }: any) {
  if (!active || !payload?.length) return null
  return (
    <div
      className="glass px-3 py-2 text-xs"
      style={{ border: '1px solid rgba(255,255,255,0.1)', borderRadius: 10 }}
    >
      <p style={{ color: '#e4e4e7' }} className="font-bold mono">
        {payload[0]?.payload?.name}
      </p>
      <p style={{ color: '#71717a' }}>{payload[0]?.value} MB</p>
    </div>
  )
}

const MB_COLORS = ['#06b6d4', '#a855f7', '#10b981', '#f59e0b', '#71717a']

export default function MemoryExplorer() {
  const [hoveredRow, setHoveredRow] = useState<string | null>(null)

  return (
    <div className="flex flex-col gap-6">
      {/* Top section: table + memory panel */}
      <div className="flex gap-4 items-start">
        {/* Research History table */}
        <GlassCard className="flex-1 min-w-0 overflow-hidden">
          {/* Table header */}
          <div className="flex items-center justify-between px-5 py-4 border-b border-white/5">
            <div className="flex items-center gap-3">
              <h2 className="text-sm font-semibold" style={{ color: '#e4e4e7' }}>
                Research History
              </h2>
              <span
                className="text-xs px-2 py-0.5 rounded-full font-semibold mono"
                style={{
                  background: 'rgba(6,182,212,0.1)',
                  border: '1px solid rgba(6,182,212,0.2)',
                  color: '#06b6d4',
                }}
              >
                {runs.length} runs
              </span>
            </div>
          </div>

          {/* Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                  {['Run ID', 'Project Name', 'Skill', 'Status', 'Model', 'Last Activity', 'Actions'].map((h) => (
                    <th
                      key={h}
                      className="px-4 py-3 text-left font-semibold tracking-wide"
                      style={{ color: '#52525b' }}
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => (
                  <motion.tr
                    key={run.id}
                    onMouseEnter={() => setHoveredRow(run.id)}
                    onMouseLeave={() => setHoveredRow(null)}
                    animate={{
                      backgroundColor:
                        hoveredRow === run.id
                          ? 'rgba(6,182,212,0.04)'
                          : 'rgba(0,0,0,0)',
                    }}
                    transition={{ duration: 0.15 }}
                    style={{
                      borderBottom: '1px solid rgba(255,255,255,0.04)',
                      borderLeft:
                        hoveredRow === run.id
                          ? '2px solid rgba(6,182,212,0.4)'
                          : '2px solid transparent',
                      cursor: 'default',
                    }}
                  >
                    <td className="px-4 py-3 mono font-medium" style={{ color: '#06b6d4' }}>
                      {run.id}
                    </td>
                    <td className="px-4 py-3 max-w-[180px]" style={{ color: '#d4d4d8' }}>
                      <span className="truncate block">{run.project}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className="mono text-xs px-2 py-0.5 rounded"
                        style={{
                          background: 'rgba(39,39,42,0.8)',
                          color: '#71717a',
                        }}
                      >
                        {run.skill}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <GlowingBadge status={run.status} />
                    </td>
                    <td className="px-4 py-3 mono" style={{ color: '#71717a' }}>
                      {run.model}
                    </td>
                    <td className="px-4 py-3" style={{ color: '#52525b' }}>
                      {run.activity}
                    </td>
                    <td className="px-4 py-3">
                      <button
                        className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium transition-all duration-150"
                        style={{
                          border: '1px solid rgba(255,255,255,0.08)',
                          color: '#71717a',
                          background: 'transparent',
                          cursor: 'pointer',
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.border = '1px solid rgba(6,182,212,0.3)'
                          e.currentTarget.style.color = '#06b6d4'
                          e.currentTarget.style.background = 'rgba(6,182,212,0.06)'
                        }}
                        onMouseLeave={(e) => {
                          e.currentTarget.style.border = '1px solid rgba(255,255,255,0.08)'
                          e.currentTarget.style.color = '#71717a'
                          e.currentTarget.style.background = 'transparent'
                        }}
                      >
                        <Eye size={11} />
                        View
                      </button>
                    </td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>

        {/* Memory breakdown panel */}
        <GlassCard className="shrink-0 p-4 flex flex-col gap-3" style={{ width: 240 }}>
          <h3 className="text-xs font-semibold tracking-widest uppercase" style={{ color: '#71717a' }}>
            Workspace Memory
          </h3>
          <div style={{ height: 160 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={memoryUsage}
                layout="vertical"
                margin={{ top: 0, right: 8, bottom: 0, left: 0 }}
              >
                <XAxis
                  type="number"
                  tick={{ fill: '#52525b', fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  tick={{ fill: '#71717a', fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                  width={56}
                />
                <Tooltip content={<MemoryTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
                <Bar dataKey="mb" radius={[0, 4, 4, 0]}>
                  {memoryUsage.map((_, i) => (
                    <Cell key={i} fill={MB_COLORS[i % MB_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="flex flex-col gap-1.5 mt-1">
            {memoryUsage.map((v, i) => (
              <div key={v.name} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-1.5">
                  <span
                    className="w-2 h-2 rounded-full shrink-0"
                    style={{ background: MB_COLORS[i % MB_COLORS.length] }}
                  />
                  <span className="mono" style={{ color: '#a1a1aa' }}>
                    {v.name}
                  </span>
                </div>
                <span style={{ color: '#52525b' }}>{v.mb} MB</span>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Vision Gallery */}
      <div className="flex flex-col gap-4">
        <div className="flex items-center gap-3">
          <h2 className="text-sm font-semibold" style={{ color: '#e4e4e7' }}>
            Vision Gallery
          </h2>
          <span style={{ color: '#71717a' }} className="text-xs">
            — MATLAB Insights
          </span>
        </div>

        <div className="grid grid-cols-3 gap-4">
          {visionArtifacts.map((artifact) => (
            <motion.div
              key={artifact.id}
              whileHover={{ y: -4, scale: 1.01 }}
              transition={{ type: 'spring', stiffness: 300, damping: 24 }}
              className="flex flex-col gap-3 p-4 rounded-2xl cursor-pointer group"
              style={{
                background: 'rgba(24,24,28,0.65)',
                backdropFilter: 'blur(20px)',
                border: `1px solid rgba(255,255,255,0.07)`,
                borderTop: `2px solid ${artifact.color}60`,
                transition: 'border-color 0.2s, box-shadow 0.2s',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = `${artifact.color}50`
                e.currentTarget.style.borderTopColor = artifact.color
                e.currentTarget.style.boxShadow = `0 8px 32px ${artifact.color}20, 0 0 0 1px ${artifact.color}20`
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = 'rgba(255,255,255,0.07)'
                e.currentTarget.style.borderTopColor = `${artifact.color}60`
                e.currentTarget.style.boxShadow = 'none'
              }}
            >
              {/* Icon */}
              <div
                className="w-10 h-10 rounded-xl flex items-center justify-center text-xl"
                style={{
                  background: `${artifact.color}15`,
                  border: `1px solid ${artifact.color}25`,
                }}
              >
                {artifact.icon}
              </div>

              {/* Text */}
              <div className="flex flex-col gap-1">
                <p
                  className="text-sm font-semibold leading-snug transition-colors duration-150"
                  style={{ color: '#e4e4e7' }}
                >
                  {artifact.title}
                </p>
                <p className="text-xs" style={{ color: '#52525b' }}>
                  {artifact.subtitle}
                </p>
                <p className="text-xs mt-1" style={{ color: '#71717a' }}>
                  {artifact.desc}
                </p>
              </div>

              {/* Color accent dot */}
              <div className="flex items-center gap-1.5 mt-auto">
                <span
                  className="w-1.5 h-1.5 rounded-full"
                  style={{ background: artifact.color }}
                />
                <span className="text-xs font-medium" style={{ color: artifact.color }}>
                  View artifact
                </span>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  )
}
