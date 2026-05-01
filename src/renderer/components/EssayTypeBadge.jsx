import { cn } from '@lib/utils'

const typeConfig = {
  argumentative: { icon: '⚔️', color: 'bg-blue-50 text-blue-700 border-blue-200' },
  narrative: { icon: '📖', color: 'bg-purple-50 text-purple-700 border-purple-200' },
  descriptive: { icon: '🎨', color: 'bg-teal-50 text-teal-700 border-teal-200' },
  expository: { icon: '📋', color: 'bg-slate-50 text-slate-700 border-slate-200' },
  unknown: { icon: '📝', color: 'bg-slate-50 text-slate-600 border-slate-200' }
}

export default function EssayTypeBadge({ essayType }) {
  const type = essayType?.toLowerCase() || 'unknown'
  const config = typeConfig[type] || typeConfig.unknown

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold capitalize',
        config.color
      )}
    >
      <span>{config.icon}</span>
      {type}
    </span>
  )
}
