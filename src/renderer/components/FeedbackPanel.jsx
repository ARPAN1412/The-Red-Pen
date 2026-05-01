import { CircleCheckBig, Lightbulb } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@ui/card'

export default function FeedbackPanel({ suggestions = [] }) {
  return (
    <Card className="border-white/70 bg-white/85">
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle className="text-lg">Revision Suggestions</CardTitle>
        <Lightbulb className="h-5 w-5 text-gold" />
      </CardHeader>

      <CardContent className="space-y-3">
        {suggestions.length > 0 ? (
          suggestions.map((suggestion) => (
            <div
              key={suggestion}
              className="flex items-start gap-3 rounded-2xl bg-mist/70 px-4 py-3"
            >
              <CircleCheckBig className="mt-0.5 h-4 w-4 shrink-0 text-pine" />
              <p className="text-sm leading-6 text-ink/75">{suggestion}</p>
            </div>
          ))
        ) : (
          <p className="rounded-2xl bg-mist/70 px-4 py-3 text-sm leading-6 text-ink/70">
            No extra suggestions were generated for this draft. The essay is already in strong shape.
          </p>
        )}
      </CardContent>
    </Card>
  )
}
