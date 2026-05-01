import { Card, CardContent, CardHeader, CardTitle } from '@ui/card'

export default function RewritePreview({ rewriteData }) {
  if (!rewriteData || !rewriteData.was_changed) {
    return null
  }

  return (
    <Card className="border-white/70 bg-white/85">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
        <CardTitle className="text-lg">✨ Rewrite Suggestion</CardTitle>
        <span className="rounded-full bg-gold/15 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-gold">
          {rewriteData.rule_applied}
        </span>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="rounded-2xl bg-ember/5 px-4 py-3">
          <p className="text-[10px] font-semibold uppercase tracking-wider text-ember/70">Before</p>
          <p className="mt-1.5 text-sm leading-6 text-ink/70 line-through decoration-ember/30">
            {rewriteData.original}
          </p>
        </div>

        <div className="rounded-2xl bg-pine/5 px-4 py-3">
          <p className="text-[10px] font-semibold uppercase tracking-wider text-pine/70">After</p>
          <p className="mt-1.5 text-sm font-medium leading-6 text-ink/85">
            {rewriteData.rewritten}
          </p>
        </div>
      </CardContent>
    </Card>
  )
}
