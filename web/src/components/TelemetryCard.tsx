import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import MiniSparkline from './MiniSparkline'

interface TelemetryCardProps {
  label: string
  value: string
  trend: string
  up: boolean
  sparkData?: number[]
  sparkColor?: string
}

export default function TelemetryCard({
  label,
  value,
  trend,
  up,
  sparkData,
  sparkColor = '#06b6d4',
}: TelemetryCardProps) {
  const isNeutral = trend === 'converged' || trend === '—'

  return (
    <div
      className="flex flex-col gap-1.5 p-3 rounded-xl"
      style={{
        background: 'rgba(24,24,28,0.7)',
        border: '1px solid rgba(255,255,255,0.07)',
        minWidth: 0,
      }}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs" style={{ color: '#71717a' }}>
          {label}
        </span>
        <span
          className="flex items-center gap-0.5 text-xs font-medium"
          style={{
            color: isNeutral ? '#71717a' : up ? '#10b981' : '#f87171',
          }}
        >
          {isNeutral ? (
            <Minus size={10} />
          ) : up ? (
            <TrendingUp size={10} />
          ) : (
            <TrendingDown size={10} />
          )}
          {trend}
        </span>
      </div>

      <p
        className="text-lg font-bold leading-none mono"
        style={{ color: '#e4e4e7' }}
      >
        {value}
      </p>

      {sparkData && sparkData.length > 0 && (
        <div className="mt-1">
          <MiniSparkline data={sparkData} color={sparkColor} height={28} />
        </div>
      )}
    </div>
  )
}
