import { cn } from '@lib/utils'

const labelColors = {
  Claim: 'bg-blue-50 border-blue-300 text-blue-800',
  Evidence: 'bg-emerald-50 border-emerald-300 text-emerald-800',
  Rebuttal: 'bg-amber-50 border-amber-300 text-amber-800',
  Background: 'bg-slate-50 border-slate-200 text-slate-600'
}

const labelIcons = {
  Claim: '💬',
  Evidence: '📊',
  Rebuttal: '⚖️',
  Background: '📝'
}

export default function SentenceHighlighter({
  sentenceClassifications = [],
  weakSentences = [],
  claimStrength = []
}) {
  if (!sentenceClassifications.length) {
    return null
  }

  const weakTexts = new Set(weakSentences.map((s) => s.text))
  const claimStrengthMap = {}
  claimStrength.forEach((c) => {
    claimStrengthMap[c.text] = c.strength
  })

  return (
    <div className="space-y-2">
      <p className="section-title mb-3">Sentence-Level Analysis</p>
      <div className="space-y-1.5">
        {sentenceClassifications.map((sentence, index) => {
          const isWeak = weakTexts.has(sentence.text)
          const strength = claimStrengthMap[sentence.text]

          return (
            <div
              key={index}
              className="group relative"
            >
              <div
                className={cn(
                  'rounded-xl border px-4 py-2.5 text-sm leading-6 transition-all',
                  labelColors[sentence.label] || labelColors.Background,
                  isWeak && 'ring-2 ring-ember/40'
                )}
              >
                <div className="flex items-start gap-2">
                  <span className="mt-0.5 shrink-0 text-xs">
                    {labelIcons[sentence.label] || '📝'}
                  </span>
                  <span className={cn(isWeak && 'underline decoration-ember/50 decoration-wavy underline-offset-4')}>
                    {sentence.text}
                  </span>
                </div>

                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  <span className="inline-flex items-center rounded-full bg-white/60 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider">
                    {sentence.label}
                  </span>
                  {strength && (
                    <span
                      className={cn(
                        'inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
                        strength === 'strong'
                          ? 'bg-pine/10 text-pine'
                          : 'bg-ember/10 text-ember'
                      )}
                    >
                      {strength === 'strong' ? '✓ Strong Claim' : '⚠ Weak Claim'}
                    </span>
                  )}
                  {isWeak && (
                    <span className="inline-flex items-center rounded-full bg-ember/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-ember">
                      Needs Revision
                    </span>
                  )}
                </div>
              </div>
            </div>
          )
        })}
      </div>

      <div className="mt-4 flex flex-wrap gap-3 text-[11px] text-ink/60">
        {Object.entries(labelColors).map(([label, _]) => (
          <div key={label} className="flex items-center gap-1.5">
            <span>{labelIcons[label]}</span>
            <span>{label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
