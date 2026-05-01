import { cn } from '@lib/utils'

export default function PercentileBadge({ overall }) {
  // Rough percentile estimation from score range
  let percentile = 50
  if (overall >= 90) percentile = 95
  else if (overall >= 85) percentile = 88
  else if (overall >= 80) percentile = 78
  else if (overall >= 75) percentile = 65
  else if (overall >= 70) percentile = 52
  else if (overall >= 65) percentile = 38
  else if (overall >= 60) percentile = 25
  else percentile = 12

  return (
    <div
      className={cn(
        'inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-semibold',
        percentile >= 75
          ? 'bg-pine/10 text-pine'
          : percentile >= 50
            ? 'bg-gold/15 text-gold'
            : 'bg-ember/10 text-ember'
      )}
    >
      <span className="text-lg">📊</span>
      <span>Better than {percentile}% of essays</span>
    </div>
  )
}
