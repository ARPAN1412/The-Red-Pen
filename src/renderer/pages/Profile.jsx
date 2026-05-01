import { useEffect, useState } from 'react'
import { RotateCcw } from 'lucide-react'
import ProgressChart from '@components/ProgressChart'
import VelocityIndicator from '@components/VelocityIndicator'
import { Button } from '@ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@ui/card'
import {
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer
} from 'recharts'
import { graderApi } from '@lib/api'
import { scoreTone } from '@lib/utils'

const allCriteria = [
  'structure', 'clarity', 'argument', 'grammar',
  'cohesion', 'originality', 'conciseness'
]

export default function Profile({ onNavigateHome }) {
  const [profile, setProfile] = useState(null)
  const [progress, setProgress] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function loadData() {
      setIsLoading(true)
      setError('')

      try {
        const [profileData, progressData] = await Promise.all([
          graderApi.getProfile(),
          graderApi.getProgress()
        ])

        if (!active) return
        setProfile(profileData)
        setProgress(progressData)
      } catch (e) {
        if (!active) return
        setError(e.message || 'Could not load profile data.')
      } finally {
        if (active) setIsLoading(false)
      }
    }

    loadData()
    return () => { active = false }
  }, [])

  if (isLoading) {
    return (
      <div className="panel px-5 py-8 text-center text-sm text-ink/60">
        Loading writing profile...
      </div>
    )
  }

  if (error) {
    return (
      <div className="panel px-5 py-8 text-center">
        <p className="text-sm font-medium text-ember">{error}</p>
      </div>
    )
  }

  const averages = profile?.averages || {}
  const submissions = profile?.total_submissions || 0
  const weakest = profile?.weakest_criterion
  const strongest = profile?.strongest_criterion
  const velocity = progress?.velocity || {}
  const essays = progress?.essays || []

  const radarData = allCriteria.map((c) => ({
    criterion: c.charAt(0).toUpperCase() + c.slice(1),
    score: averages[c] || 0
  }))

  return (
    <div className="space-y-6">
      <section className="panel px-5 py-6 sm:px-7">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="section-title">Writing Profile</p>
            <h2 className="mt-2 text-3xl">Your writing patterns & progress</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-ink/70">
              Tracks your average scores, recurring weaknesses, and improvement velocity across all
              graded submissions.
            </p>
          </div>

          <Button type="button" variant="secondary" onClick={onNavigateHome}>
            <RotateCcw className="mr-2 h-4 w-4" />
            Back To Workspace
          </Button>
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-4">
          <Card className="border-white/70 bg-ink text-paper">
            <CardContent className="pt-6">
              <p className="section-title !text-paper/60">Total Submissions</p>
              <p className="mt-3 text-5xl font-bold">{submissions}</p>
            </CardContent>
          </Card>

          {weakest && (
            <Card className="border-ember/20 bg-ember/5">
              <CardContent className="pt-6">
                <p className="section-title !text-ember/70">Weakest Criterion</p>
                <p className="mt-3 text-2xl font-bold capitalize text-ember">{weakest}</p>
                <p className="mt-1 text-sm text-ink/60">
                  Score: {(averages[weakest] || 0).toFixed(1)}
                </p>
              </CardContent>
            </Card>
          )}

          {strongest && (
            <Card className="border-pine/20 bg-pine/5">
              <CardContent className="pt-6">
                <p className="section-title !text-pine/70">Strongest Criterion</p>
                <p className="mt-3 text-2xl font-bold capitalize text-pine">{strongest}</p>
                <p className="mt-1 text-sm text-ink/60">
                  Score: {(averages[strongest] || 0).toFixed(1)}
                </p>
              </CardContent>
            </Card>
          )}

          <Card className="border-white/70 bg-white/85">
            <CardContent className="pt-6">
              <p className="section-title">Overall Average</p>
              <p className="mt-3 text-3xl font-bold">
                {submissions > 0
                  ? (
                      (Object.values(averages).reduce((a, b) => a + b, 0) /
                        Math.max(Object.keys(averages).length, 1)) *
                      10
                    ).toFixed(0)
                  : '—'}
              </p>
              <p className="mt-1 text-sm text-ink/60">out of 100</p>
            </CardContent>
          </Card>
        </div>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <Card className="border-white/70 bg-white/85">
          <CardHeader>
            <CardTitle className="text-lg">Average Scores Radar</CardTitle>
          </CardHeader>
          <CardContent className="h-[360px]">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData} outerRadius="70%">
                <PolarGrid stroke="#d4deee" />
                <PolarAngleAxis
                  dataKey="criterion"
                  tick={{ fill: '#405a8d', fontSize: 11 }}
                />
                <Radar
                  dataKey="score"
                  stroke="#405a8d"
                  fill="#c96c42"
                  fillOpacity={0.34}
                  strokeWidth={2}
                />
              </RadarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card className="border-white/70 bg-white/85">
          <CardHeader>
            <CardTitle className="text-lg">Improvement Velocity</CardTitle>
            <p className="text-sm text-ink/60">How each criterion is trending</p>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {allCriteria.map((criterion) => (
                <div
                  key={criterion}
                  className="flex items-center justify-between rounded-2xl bg-mist/70 px-4 py-3"
                >
                  <div>
                    <p className="text-sm font-semibold capitalize">{criterion}</p>
                    <p className={`text-xl font-bold ${scoreTone(averages[criterion] || 0)}`}>
                      {(averages[criterion] || 0).toFixed(1)}
                      <span className="text-sm text-ink/40">/10</span>
                    </p>
                  </div>
                  <VelocityIndicator velocity={velocity[criterion]} />
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </section>

      <section>
        <ProgressChart progressData={essays} />
      </section>

      {weakest && submissions >= 3 && (
        <section className="panel px-5 py-6 sm:px-7">
          <div className="flex items-start gap-3">
            <div className="rounded-2xl bg-ember/10 p-3 text-ember">
              <span className="text-xl">🎯</span>
            </div>
            <div>
              <p className="section-title">Adaptive Focus</p>
              <h3 className="mt-1 text-xl">
                Focus on <span className="font-bold capitalize text-ember">{weakest}</span>
              </h3>
              <p className="mt-2 text-sm leading-6 text-ink/70">
                Over your last {submissions} submissions, <strong className="capitalize">{weakest}</strong> has
                been your weakest area with an average score of{' '}
                <strong>{(averages[weakest] || 0).toFixed(1)}/10</strong>. Future suggestions will
                prioritise improvements in this criterion.
              </p>
            </div>
          </div>
        </section>
      )}
    </div>
  )
}
