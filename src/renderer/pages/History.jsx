import { useEffect, useState } from 'react'
import { RotateCcw, Trash2 } from 'lucide-react'
import { Button } from '@ui/button'
import { Card, CardContent } from '@ui/card'
import { graderApi } from '@lib/api'
import { formatTimestamp } from '@lib/utils'

export default function History({ refreshKey, onNavigateHome, onOpenEntry }) {
  const [records, setRecords] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [deletingId, setDeletingId] = useState(null)

  useEffect(() => {
    let active = true

    async function loadHistory() {
      setIsLoading(true)
      setError('')

      try {
        const items = await graderApi.getHistory()
        if (!active) {
          return
        }
        setRecords(items)
      } catch (nextError) {
        if (!active) {
          return
        }
        setError(nextError.message || 'History could not be loaded.')
      } finally {
        if (active) {
          setIsLoading(false)
        }
      }
    }

    loadHistory()

    return () => {
      active = false
    }
  }, [refreshKey])

  async function handleDelete(id) {
    setDeletingId(id)
    setError('')

    try {
      await graderApi.deleteHistory(id)
      setRecords((current) => current.filter((record) => record.id !== id))
    } catch (nextError) {
      setError(nextError.message || 'The record could not be deleted.')
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div className="panel px-5 py-6 sm:px-7">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="section-title">SQLite Archive</p>
          <h2 className="mt-2 text-3xl">Past graded essays</h2>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-ink/70">
            Every grading request is saved locally so you can reopen or delete it later.
          </p>
        </div>

        <Button type="button" variant="secondary" onClick={onNavigateHome}>
          <RotateCcw className="mr-2 h-4 w-4" />
          Back To Workspace
        </Button>
      </div>

      {error ? <p className="mt-5 text-sm font-medium text-ember">{error}</p> : null}

      {isLoading ? (
        <div className="mt-8 rounded-[28px] bg-mist/70 px-5 py-8 text-sm text-ink/65">
          Loading local history...
        </div>
      ) : null}

      {!isLoading && records.length === 0 ? (
        <div className="mt-8 rounded-[28px] bg-mist/70 px-5 py-8 text-sm leading-6 text-ink/70">
          No essays have been stored yet. Grade your first draft to populate the SQLite history.
        </div>
      ) : null}

      {!isLoading ? (
        <div className="mt-8 grid gap-4">
          {records.map((record) => (
            <Card
              key={record.id}
              className="border-white/70 bg-white/85"
            >
              <CardContent className="grid gap-5 pt-6 lg:grid-cols-[1.2fr_0.8fr_auto] lg:items-center">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="rounded-full bg-ink px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-paper">
                      {record.grade}
                    </span>
                    <span className="text-sm text-ink/55">
                      {formatTimestamp(record.graded_at)}
                    </span>
                    <span className="text-sm text-ink/55">
                      {record.word_count} words
                    </span>
                  </div>

                  <p className="mt-4 line-clamp-3 text-sm leading-6 text-ink/70">
                    {record.essay_text}
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3 text-sm text-ink/75">
                  <div className="rounded-2xl bg-mist/70 px-3 py-3">
                    <p className="section-title">Overall</p>
                    <p className="mt-2 text-xl font-bold">{Math.round(record.overall)}</p>
                  </div>
                  <div className="rounded-2xl bg-mist/70 px-3 py-3">
                    <p className="section-title">Structure</p>
                    <p className="mt-2 text-xl font-bold">{Number(record.structure).toFixed(1)}</p>
                  </div>
                  <div className="rounded-2xl bg-mist/70 px-3 py-3">
                    <p className="section-title">Clarity</p>
                    <p className="mt-2 text-xl font-bold">{Number(record.clarity).toFixed(1)}</p>
                  </div>
                  <div className="rounded-2xl bg-mist/70 px-3 py-3">
                    <p className="section-title">Argument</p>
                    <p className="mt-2 text-xl font-bold">{Number(record.argument).toFixed(1)}</p>
                  </div>
                  <div className="rounded-2xl bg-mist/70 px-3 py-3">
                    <p className="section-title">Grammar</p>
                    <p className="mt-2 text-xl font-bold">{Number(record.grammar).toFixed(1)}</p>
                  </div>
                </div>

                <div className="flex gap-2 lg:flex-col">
                  <Button
                    type="button"
                    className="w-full lg:min-w-[132px]"
                    onClick={() => onOpenEntry(record)}
                  >
                    Review
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    className="w-full lg:min-w-[132px]"
                    onClick={() => handleDelete(record.id)}
                    disabled={deletingId === record.id}
                  >
                    <Trash2 className="mr-2 h-4 w-4" />
                    {deletingId === record.id ? 'Deleting...' : 'Delete'}
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : null}
    </div>
  )
}
