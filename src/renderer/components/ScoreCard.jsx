import { Card, CardContent, CardHeader, CardTitle } from '@ui/card'
import { scoreTone } from '@lib/utils'

export default function ScoreCard({ title, score, feedback }) {
  const percent = Math.max(0, Math.min(100, Number(score) * 10))

  return (
    <Card className="h-full border-white/70 bg-white/85">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-4">
          <CardTitle className="text-lg">{title}</CardTitle>
          <div className={`text-3xl font-bold ${scoreTone(score)}`}>
            {Number(score).toFixed(1)}
            <span className="text-sm text-ink/40">/10</span>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="h-2 overflow-hidden rounded-full bg-mist">
          <div
            className="h-full rounded-full bg-gradient-to-r from-slateblue via-gold to-ember transition-[width]"
            style={{ width: `${percent}%` }}
          />
        </div>

        <p className="text-sm leading-6 text-ink/70">{feedback}</p>
      </CardContent>
    </Card>
  )
}
