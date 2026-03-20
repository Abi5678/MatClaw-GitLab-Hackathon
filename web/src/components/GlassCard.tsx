import React from 'react'
import { motion } from 'framer-motion'
import type { ReactNode } from 'react'

interface GlassCardProps {
  children: ReactNode
  className?: string
  glow?: 'cyan' | 'purple' | 'green' | 'none'
  hover?: boolean
  style?: React.CSSProperties
}

const glowMap: Record<string, string> = {
  cyan: 'glow-cyan',
  purple: 'glow-purple',
  green: 'glow-green',
  none: '',
}

export default function GlassCard({
  children,
  className = '',
  glow = 'none',
  hover = false,
  style,
}: GlassCardProps) {
  return (
    <motion.div
      whileHover={hover ? { scale: 1.005 } : undefined}
      transition={{ type: 'spring', stiffness: 300, damping: 30 }}
      className={[
        'glass',
        glow !== 'none' ? glowMap[glow] : '',
        hover ? 'glass-hover cursor-pointer' : '',
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      style={style}
    >
      {children}
    </motion.div>
  )
}
