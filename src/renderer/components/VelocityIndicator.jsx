import { cn } from '@lib/utils'

export default function VelocityIndicator({ velocity }) {
  if (!velocity) {
    return null
  }

  const { direction, label } = velocity

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider',
        direction === 'improving' && 'bg-pine/10 text-pine',
        direction === 'declining' && 'bg-ember/10 text-ember',
        direction === 'stable' && 'bg-slate-100 text-slate-500'
      )}
    >
      {label}
    </span>
  )
}
