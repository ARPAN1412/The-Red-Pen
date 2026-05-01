import { startTransition, useEffect, useState } from 'react'
import Navbar from '@components/Navbar'
import Home from '@pages/Home'
import Results from '@pages/Results'
import History from '@pages/History'
import Profile from '@pages/Profile'
import { graderApi } from '@lib/api'

const pages = {
  home: 'home',
  results: 'results',
  history: 'history',
  profile: 'profile'
}

const allCriteria = ['structure', 'clarity', 'argument', 'grammar', 'cohesion', 'originality', 'conciseness']

function fallbackFeedback(criterion, score) {
  if (score >= 8) {
    return `Strong ${criterion} performance with only minor room for refinement.`
  }

  if (score >= 6) {
    return `${criterion[0].toUpperCase()}${criterion.slice(1)} is solid, but sharper revision could raise the score.`
  }

  return `${criterion[0].toUpperCase()}${criterion.slice(1)} needs more revision to become consistent and convincing.`
}

function normalizeHistoryEntry(entry) {
  const result = {
    id: entry.id,
    essay_text: entry.essay_text,
    overall: entry.overall,
    grade: entry.grade,
    suggestions: entry.suggestions ?? [],
    word_count: entry.word_count,
    graded_at: entry.graded_at,
    essay_type: entry.essay_type || 'unknown',
    sentence_classifications: [],
    claim_strength_analysis: [],
    weak_sentences: [],
    rewrite_preview: null,
    extended_features: {}
  }

  allCriteria.forEach((criterion) => {
    const payload = entry[criterion]
    if (payload && typeof payload === 'object') {
      result[criterion] = payload
      return
    }

    result[criterion] = {
      score: Number(entry[criterion] ?? 0),
      feedback: entry[`${criterion}_feedback`] || fallbackFeedback(criterion, Number(entry[criterion] ?? 0))
    }
  })

  return result
}

export default function App() {
  const [page, setPage] = useState(pages.home)
  const [essayText, setEssayText] = useState('')
  const [latestResult, setLatestResult] = useState(null)
  const [historyVersion, setHistoryVersion] = useState(0)
  const [backendStatus, setBackendStatus] = useState({
    state: 'checking',
    detail: 'Connecting to the local Python scorer...'
  })

  useEffect(() => {
    let active = true

    async function pollHealth() {
      try {
        const health = await graderApi.getHealth()
        if (!active) {
          return
        }

        const detail = health.model_ready
          ? `Local model ready in ${health.model_mode} mode`
          : 'Server online, waiting for the model bundle'

        setBackendStatus({
          state: 'online',
          detail
        })
      } catch (error) {
        if (!active) {
          return
        }

        setBackendStatus({
          state: 'offline',
          detail: error.message || 'The local scoring service is unavailable.'
        })
      }
    }

    pollHealth()
    const interval = setInterval(pollHealth, 15000)

    return () => {
      active = false
      clearInterval(interval)
    }
  }, [])

  async function handleGradeEssay(nextEssay) {
    const result = await graderApi.gradeEssay(nextEssay)
    setEssayText(nextEssay)
    setLatestResult(result)
    setHistoryVersion((value) => value + 1)
    startTransition(() => setPage(pages.results))
    return result
  }

  function handleNavigate(nextPage) {
    startTransition(() => setPage(nextPage))
  }

  async function handleLoadSampleEssay() {
    const sample = await graderApi.getSampleEssay()
    setEssayText(sample.essay || '')
    return sample
  }

  async function handleGradeAnother() {
    await handleLoadSampleEssay()
    startTransition(() => setPage(pages.home))
  }

  function handleOpenHistoryEntry(entry) {
    setEssayText(entry.essay_text || '')
    setLatestResult(normalizeHistoryEntry(entry))
    startTransition(() => setPage(pages.results))
  }

  return (
    <div className="min-h-screen px-4 py-5 text-ink sm:px-6 lg:px-8">
      <div className="mx-auto flex min-h-[calc(100vh-2.5rem)] max-w-7xl flex-col gap-6">
        <Navbar
          currentPage={page}
          backendStatus={backendStatus}
          onNavigate={handleNavigate}
        />

        <main className="flex-1">
          {page === pages.home && (
            <Home
              essayText={essayText}
              onEssayTextChange={setEssayText}
              onGradeEssay={handleGradeEssay}
              onNavigateHistory={() => handleNavigate(pages.history)}
              onLoadSample={handleLoadSampleEssay}
            />
          )}

          {page === pages.results && (
            <Results
              essayText={essayText}
              result={latestResult}
              onGradeAnother={handleGradeAnother}
              onNavigateHistory={() => handleNavigate(pages.history)}
            />
          )}

          {page === pages.history && (
            <History
              refreshKey={historyVersion}
              onNavigateHome={() => handleNavigate(pages.home)}
              onOpenEntry={handleOpenHistoryEntry}
            />
          )}

          {page === pages.profile && (
            <Profile
              onNavigateHome={() => handleNavigate(pages.home)}
            />
          )}
        </main>
      </div>
    </div>
  )
}
