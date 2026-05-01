import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@ui/card'

const criterionColors = {
  structure: '#405a8d',
  clarity: '#2f6654',
  argument: '#c96c42',
  grammar: '#d2a94d',
  cohesion: '#6366f1',
  originality: '#ec4899',
  conciseness: '#14b8a6'
}

const allCriteria = [
  'structure', 'clarity', 'argument', 'grammar',
  'cohesion', 'originality', 'conciseness'
]

export default function ProgressChart({ progressData = [] }) {
  if (!progressData.length) {
    return (
      <Card className="border-white/70 bg-white/85">
        <CardContent className="py-8 text-center text-sm text-ink/60">
          Grade at least 2 essays to see progress trends.
        </CardContent>
      </Card>
    )
  }

  const chartData = progressData.map((entry, index) => ({
    index: index + 1,
    label: `#${index + 1}`,
    ...allCriteria.reduce((acc, c) => {
      acc[c] = entry[c] != null ? Number(entry[c]) : null
      return acc
    }, {})
  }))

  return (
    <Card className="border-white/70 bg-white/85">
      <CardHeader>
        <CardTitle className="text-lg">Score Progress</CardTitle>
        <p className="text-sm text-ink/60">Criterion scores over your last {progressData.length} submissions</p>
      </CardHeader>
      <CardContent className="h-[380px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#64748b' }} />
            <YAxis domain={[0, 10]} tick={{ fontSize: 11, fill: '#64748b' }} />
            <Tooltip
              contentStyle={{
                borderRadius: '12px',
                border: '1px solid #e2e8f0',
                fontSize: '12px'
              }}
            />
            <Legend
              wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }}
            />
            {allCriteria.map((criterion) => (
              <Line
                key={criterion}
                type="monotone"
                dataKey={criterion}
                stroke={criterionColors[criterion]}
                strokeWidth={2}
                dot={{ r: 3 }}
                activeDot={{ r: 5 }}
                connectNulls
                name={criterion.charAt(0).toUpperCase() + criterion.slice(1)}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  )
}
