import { useDeferredValue, useState } from 'react'
import { ArrowRight, FolderClock, Sparkles } from 'lucide-react'
import { Button } from '@ui/button'
import { Card, CardContent } from '@ui/card'

const prompts = [
  'Paste an argumentative, analytical, or persuasive essay draft.',
  'Use paragraphs so the structure model can read the flow of ideas.',
  'A minimum of 20 words is required before grading can begin.'
]

export default function Home({
  essayText,
  onEssayTextChange,
  onGradeEssay,
  onNavigateHistory,
  onLoadSample
}) {
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isLoadingSample, setIsLoadingSample] = useState(false)
  const [error, setError] = useState('')
  const deferredEssay = useDeferredValue(essayText)

  const trimmedEssay = deferredEssay.trim()
  const wordCount = trimmedEssay ? trimmedEssay.split(/\s+/).length : 0

  async function handleSubmit() {
    setError('')
    setIsSubmitting(true)

    try {
      await onGradeEssay(essayText)
    } catch (nextError) {
      setError(nextError.message || 'Grading failed. Please try again.')
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleLoadSample() {
    setError('')
    setIsLoadingSample(true)

    try {
      await onLoadSample()
    } catch (nextError) {
      setError(nextError.message || 'Could not load a sample essay.')
    } finally {
      setIsLoadingSample(false)
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1.5fr)_360px]">
      <section className="panel px-5 py-6 sm:px-7">
        <div className="flex flex-col gap-5">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="section-title">Essay Workspace</p>
              <h2 className="mt-2 text-3xl">Draft, paste, and grade locally</h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-ink/70">
                This workspace sends your essay to a local Flask model on the same machine,
                scores structure, clarity, argument, and grammar, then stores the result in SQLite.
              </p>
            </div>

            <div className="flex gap-2">
              <Button
                type="button"
                variant="secondary"
                onClick={handleLoadSample}
                disabled={isLoadingSample}
              >
                <Sparkles className="mr-2 h-4 w-4" />
                {isLoadingSample ? 'Loading Sample...' : 'Load Sample'}
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={onNavigateHistory}
              >
                <FolderClock className="mr-2 h-4 w-4" />
                Open History
              </Button>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <Card className="border-white/70 bg-mist/70">
              <CardContent className="pt-6">
                <p className="section-title">Word Count</p>
                <p className="mt-3 text-3xl font-bold">{wordCount}</p>
              </CardContent>
            </Card>

            <Card className="border-white/70 bg-white/80">
              <CardContent className="pt-6">
                <p className="section-title">Criteria</p>
                <p className="mt-3 text-lg font-semibold">7 dimensions</p>
                <p className="mt-1 text-sm text-ink/70">
                  Structure, clarity, argument, grammar, cohesion, originality, and conciseness.
                </p>
              </CardContent>
            </Card>

            <Card className="border-white/70 bg-white/80">
              <CardContent className="pt-6">
                <p className="section-title">Mode</p>
                <p className="mt-3 text-lg font-semibold">Fully offline</p>
                <p className="mt-1 text-sm text-ink/70">
                  No cloud API and no internet dependency after setup.
                </p>
              </CardContent>
            </Card>
          </div>

          <div className="overflow-hidden rounded-[28px] border border-slate-200 bg-white/85 shadow-panel">
            <textarea
              value={essayText}
              onChange={(event) => onEssayTextChange(event.target.value)}
              placeholder="Paste an essay draft here..."
              className="min-h-[420px] w-full resize-none border-0 bg-transparent px-6 py-6 font-body text-base leading-7 text-ink outline-none placeholder:text-ink/35"
            />
          </div>

          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              {error ? (
                <p className="text-sm font-medium text-ember">{error}</p>
              ) : (
                <p className="text-sm text-ink/60">
                  Essays under 20 words will be rejected by the local API.
                </p>
              )}
            </div>

            <Button
              type="button"
              onClick={handleSubmit}
              disabled={isSubmitting || wordCount < 20}
              className="min-w-[180px]"
            >
              {isSubmitting ? 'Grading...' : 'Grade Essay'}
              <ArrowRight className="ml-2 h-4 w-4" />
            </Button>
          </div>
        </div>
      </section>

      <aside className="flex flex-col gap-6">
        <Card className="border-white/70 bg-white/85">
          <CardContent className="space-y-4 pt-6">
            <div>
              <p className="section-title">Before You Grade</p>
              <h3 className="mt-2 text-2xl">Give the model a readable draft</h3>
            </div>

            <div className="space-y-3">
              {prompts.map((prompt) => (
                <div
                  key={prompt}
                  className="rounded-2xl bg-mist/70 px-4 py-3 text-sm leading-6 text-ink/75"
                >
                  {prompt}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="border-white/70 bg-ink text-paper">
          <CardContent className="space-y-4 pt-6">
            <p className="section-title !text-paper/60">Pipeline</p>
            <div className="space-y-3 text-sm leading-6 text-paper/80">
              <p>Electron IPC proxies the essay to a local Flask server on port 5050.</p>
              <p>Feature extraction blends readability, discourse, and grammar signals.</p>
              <p>Scores and suggestions are written to SQLite so every essay stays on device.</p>
            </div>
          </CardContent>
        </Card>
      </aside>
    </div>
  )
}
