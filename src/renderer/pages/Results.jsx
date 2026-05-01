import { useState } from 'react'
import { ArrowLeft, History } from 'lucide-react'
import EssayTypeBadge from '@components/EssayTypeBadge'
import FeedbackPanel from '@components/FeedbackPanel'
import PercentileBadge from '@components/PercentileBadge'
import CriteriaRadarChart from '@components/RadarChart'
import RewritePreview from '@components/RewritePreview'
import ScoreCard from '@components/ScoreCard'
import SentenceHighlighter from '@components/SentenceHighlighter'
import { Button } from '@ui/button'
import { Card, CardContent } from '@ui/card'
import { formatTimestamp } from '@lib/utils'

const primaryCriteria = [
  { key: 'structure', title: 'Structure' },
  { key: 'clarity', title: 'Clarity' },
  { key: 'argument', title: 'Argument' },
  { key: 'grammar', title: 'Grammar' }
]

const newCriteria = [
  { key: 'cohesion', title: 'Cohesion' },
  { key: 'originality', title: 'Originality' },
  { key: 'conciseness', title: 'Conciseness' }
]

export default function Results({ essayText, result, onGradeAnother, onNavigateHistory }) {
  const [isLoadingSample, setIsLoadingSample] = useState(false)
  const [error, setError] = useState('')

  async function handleGradeAnother() {
    setError('')
    setIsLoadingSample(true)

    try {
      await onGradeAnother()
    } catch (nextError) {
      setError(nextError.message || 'Could not load another essay.')
    } finally {
      setIsLoadingSample(false)
    }
  }

  if (!result) {
    return (
      <div className="panel flex min-h-[500px] flex-col items-center justify-center gap-4 px-6 text-center">
        <p className="section-title">Results</p>
        <h2 className="text-3xl">No essay has been graded yet</h2>
        <p className="max-w-xl text-sm leading-6 text-ink/70">
          Head back to the workspace, paste a draft, and the local scorer will generate the first report.
        </p>
        <Button type="button" onClick={handleGradeAnother} disabled={isLoadingSample}>
          Start Grading
        </Button>
      </div>
    )
  }

  const extendedFeatures = result.extended_features || {}

  return (
    <div className="space-y-6">
      {/* Header */}
      <section className="panel px-5 py-6 sm:px-7">
        <div className="flex flex-col gap-5 xl:flex-row xl:items-end xl:justify-between">
          <div>
            <p className="section-title">Latest Result</p>
            <h2 className="mt-2 text-3xl">7-criteria report and revision plan</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-ink/70">
              Scores are generated locally across structure, clarity, argument, grammar, cohesion,
              originality, and conciseness.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="secondary"
              onClick={handleGradeAnother}
              disabled={isLoadingSample}
            >
              <ArrowLeft className="mr-2 h-4 w-4" />
              {isLoadingSample ? 'Loading Another...' : 'Grade Another'}
            </Button>
            <Button type="button" variant="ghost" onClick={onNavigateHistory}>
              <History className="mr-2 h-4 w-4" />
              Open History
            </Button>
          </div>
        </div>

        {error ? (
          <p className="mt-4 text-sm font-medium text-ember">{error}</p>
        ) : null}

        {/* Overall + Meta */}
        <div className="mt-6 grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
          <Card className="border-white/70 bg-ink text-paper">
            <CardContent className="grid gap-6 pt-6 sm:grid-cols-3">
              <div>
                <p className="section-title !text-paper/60">Letter Grade</p>
                <p className="mt-3 text-5xl font-bold text-paper">{result.grade}</p>
              </div>

              <div>
                <p className="section-title !text-paper/60">Overall Score</p>
                <p className="mt-3 text-5xl font-bold text-paper">{Math.round(result.overall)}</p>
                <p className="mt-1 text-sm text-paper/70">out of 100</p>
              </div>

              <div className="space-y-4">
                <div>
                  <p className="section-title !text-paper/60">Word Count</p>
                  <p className="mt-2 text-xl font-semibold text-paper">{result.word_count}</p>
                </div>
                <div>
                  <p className="section-title !text-paper/60">Saved</p>
                  <p className="mt-2 text-sm text-paper/80">
                    {result.graded_at ? formatTimestamp(result.graded_at) : 'Saved to local history'}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          <CriteriaRadarChart result={result} />
        </div>

        {/* Badges row */}
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <PercentileBadge overall={result.overall} />
          <EssayTypeBadge essayType={result.essay_type} />
        </div>
      </section>

      {/* Primary 4 criteria */}
      <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <div className="grid gap-6 sm:grid-cols-2">
          {primaryCriteria.map((criterion) => {
            const data = result[criterion.key]
            if (!data) return null
            return (
              <ScoreCard
                key={criterion.key}
                title={criterion.title}
                score={data.score}
                feedback={data.feedback}
              />
            )
          })}
        </div>

        <FeedbackPanel suggestions={result.suggestions} />
      </section>

      {/* New criteria (v2.0) */}
      <section>
        <p className="section-title mb-4">Advanced Dimensions</p>
        <div className="grid gap-6 sm:grid-cols-3">
          {newCriteria.map((criterion) => {
            const data = result[criterion.key]
            if (!data) return null
            return (
              <ScoreCard
                key={criterion.key}
                title={criterion.title}
                score={data.score}
                feedback={data.feedback}
              />
            )
          })}
        </div>
      </section>

      {/* Extended Insights */}
      {Object.keys(extendedFeatures).length > 0 && (
        <section className="panel px-5 py-6 sm:px-7">
          <p className="section-title mb-4">NLP Insights</p>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: 'Discourse Coherence', value: extendedFeatures.discourse_coherence, format: 'pct' },
              { label: 'Topic Drift', value: extendedFeatures.topic_drift, format: 'num' },
              { label: 'AWL Coverage', value: extendedFeatures.awl_coverage, format: 'pct' },
              { label: 'Lexical Sophistication', value: extendedFeatures.lexical_sophistication, format: 'pct' },
              { label: 'Tone Formality', value: extendedFeatures.tone_formality, format: 'pct' },
              { label: 'Tone Consistency', value: extendedFeatures.tone_consistency, format: 'pct' },
              { label: 'Clichés Found', value: extendedFeatures.cliche_count, format: 'int' },
              { label: 'Hedge Words', value: extendedFeatures.hedge_count, format: 'int' },
              { label: 'Redundant Phrases', value: extendedFeatures.redundant_phrases, format: 'int' },
              { label: 'Collocation Errors', value: extendedFeatures.collocation_errors, format: 'int' },
              { label: 'Evidence Quality', value: extendedFeatures.evidence_quality, format: 'score' },
              { label: 'Argumentation Depth', value: extendedFeatures.argumentation_depth, format: 'score' }
            ].map((item) => (
              <div key={item.label} className="rounded-2xl bg-mist/70 px-4 py-3">
                <p className="text-[10px] font-semibold uppercase tracking-wider text-ink/50">
                  {item.label}
                </p>
                <p className="mt-1 text-lg font-bold">
                  {item.format === 'pct'
                    ? `${((item.value || 0) * 100).toFixed(0)}%`
                    : item.format === 'int'
                      ? item.value ?? 0
                      : item.format === 'score'
                        ? `${(item.value || 0).toFixed(1)}/10`
                        : (item.value || 0).toFixed(2)}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Rewrite Preview */}
      <RewritePreview rewriteData={result.rewrite_preview} />

      {/* Sentence Analysis */}
      {result.sentence_classifications?.length > 0 && (
        <section className="panel px-5 py-6 sm:px-7">
          <SentenceHighlighter
            sentenceClassifications={result.sentence_classifications}
            weakSentences={result.weak_sentences || []}
            claimStrength={result.claim_strength_analysis || []}
          />
        </section>
      )}
    </div>
  )
}
