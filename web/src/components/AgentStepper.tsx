import { motion } from 'framer-motion'
import { Search, Lightbulb, Zap, Check } from 'lucide-react'

interface AgentStepperProps {
  activeStep: 0 | 1 | 2
}

const STEPS = [
  {
    icon: Search,
    label: 'Research',
    subtitle: 'Gather data & analyze workspace',
  },
  {
    icon: Lightbulb,
    label: 'Plan',
    subtitle: 'Synthesize strategy with LLM',
  },
  {
    icon: Zap,
    label: 'Execute',
    subtitle: 'Run MATLAB & apply results',
  },
]

export default function AgentStepper({ activeStep }: AgentStepperProps) {
  return (
    <div className="flex flex-col gap-0">
      {STEPS.map((step, idx) => {
        const isActive = idx === activeStep
        const isCompleted = idx < activeStep
        const isPending = idx > activeStep
        const Icon = step.icon

        return (
          <div key={step.label} className="flex flex-col">
            <div className="flex items-start gap-3">
              {/* Icon / Status indicator */}
              <div className="flex flex-col items-center">
                <motion.div
                  animate={
                    isActive
                      ? { boxShadow: ['0 0 0 0 rgba(16,185,129,0.4)', '0 0 0 8px rgba(16,185,129,0)', '0 0 0 0 rgba(16,185,129,0.4)'] }
                      : { boxShadow: '0 0 0 0 rgba(16,185,129,0)' }
                  }
                  transition={isActive ? { duration: 2, repeat: Infinity, ease: 'easeOut' } : {}}
                  className="w-8 h-8 rounded-full flex items-center justify-center shrink-0"
                  style={{
                    background: isCompleted
                      ? 'rgba(16,185,129,0.15)'
                      : isActive
                      ? 'rgba(6,182,212,0.15)'
                      : 'rgba(39,39,42,0.6)',
                    border: isCompleted
                      ? '1px solid rgba(16,185,129,0.4)'
                      : isActive
                      ? '1px solid rgba(6,182,212,0.4)'
                      : '1px solid rgba(255,255,255,0.07)',
                  }}
                >
                  {isCompleted ? (
                    <Check size={14} style={{ color: '#10b981' }} />
                  ) : (
                    <Icon
                      size={14}
                      style={{
                        color: isActive ? '#06b6d4' : '#52525b',
                      }}
                    />
                  )}
                </motion.div>

                {/* Connector line */}
                {idx < STEPS.length - 1 && (
                  <div className="w-px flex-1 mt-1 mb-1" style={{ minHeight: 24 }}>
                    <motion.div
                      className="w-full h-full"
                      animate={{
                        background: isCompleted
                          ? 'linear-gradient(to bottom, rgba(16,185,129,0.5), rgba(6,182,212,0.3))'
                          : 'rgba(255,255,255,0.06)',
                      }}
                      transition={{ duration: 0.4 }}
                      style={{ width: 1, minHeight: 24, margin: '0 auto' }}
                    />
                  </div>
                )}
              </div>

              {/* Text */}
              <div className="pb-4">
                <motion.p
                  animate={{
                    color: isActive ? '#06b6d4' : isCompleted ? '#10b981' : '#52525b',
                  }}
                  transition={{ duration: 0.3 }}
                  className="text-sm font-semibold leading-none mb-1"
                >
                  {step.label}
                </motion.p>
                <p
                  className="text-xs leading-snug"
                  style={{ color: isPending ? '#3f3f46' : '#71717a' }}
                >
                  {step.subtitle}
                </p>
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}
