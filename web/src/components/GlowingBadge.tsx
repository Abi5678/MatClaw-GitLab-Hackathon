import { motion } from 'framer-motion'

type Status = 'COMPLETED' | 'ACTIVE' | 'ARCHIVED' | string

interface GlowingBadgeProps {
  status: Status
  customColor?: string
}

const PRESETS: Record<string, { dot: string; text: string; bg: string; border: string; glow: string }> = {
  COMPLETED: {
    dot: '#10b981',
    text: '#10b981',
    bg: 'rgba(16,185,129,0.08)',
    border: 'rgba(16,185,129,0.25)',
    glow: '0 0 12px rgba(16,185,129,0.2)',
  },
  ACTIVE: {
    dot: '#06b6d4',
    text: '#06b6d4',
    bg: 'rgba(6,182,212,0.08)',
    border: 'rgba(6,182,212,0.25)',
    glow: '0 0 12px rgba(6,182,212,0.2)',
  },
  ARCHIVED: {
    dot: '#52525b',
    text: '#71717a',
    bg: 'rgba(82,82,91,0.1)',
    border: 'rgba(82,82,91,0.2)',
    glow: 'none',
  },
}

function getPreset(status: Status) {
  if (PRESETS[status]) return PRESETS[status]
  return {
    dot: '#a1a1aa',
    text: '#a1a1aa',
    bg: 'rgba(161,161,170,0.08)',
    border: 'rgba(161,161,170,0.2)',
    glow: 'none',
  }
}

export default function GlowingBadge({ status, customColor }: GlowingBadgeProps) {
  const preset = getPreset(status)
  const dotColor = customColor ?? preset.dot
  const textColor = customColor ?? preset.text

  return (
    <span
      className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold tracking-wide whitespace-nowrap"
      style={{
        background: preset.bg,
        border: `1px solid ${preset.border}`,
        boxShadow: preset.glow === 'none' ? undefined : preset.glow,
        color: textColor,
      }}
    >
      {status === 'ACTIVE' ? (
        <motion.span
          animate={{ opacity: [1, 0.3, 1] }}
          transition={{ duration: 1.4, repeat: Infinity, ease: 'easeInOut' }}
          className="w-1.5 h-1.5 rounded-full"
          style={{ background: dotColor, display: 'inline-block', boxShadow: `0 0 6px ${dotColor}` }}
        />
      ) : (
        <span
          className="w-1.5 h-1.5 rounded-full inline-block"
          style={{ background: dotColor }}
        />
      )}
      {status}
    </span>
  )
}
