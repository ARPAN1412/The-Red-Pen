import {
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart as RechartsRadarChart,
  ResponsiveContainer
} from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@ui/card'

export default function CriteriaRadarChart({ result }) {
  const data = [
    { criterion: 'Structure', score: result.structure?.score ?? result.structure ?? 0 },
    { criterion: 'Clarity', score: result.clarity?.score ?? result.clarity ?? 0 },
    { criterion: 'Argument', score: result.argument?.score ?? result.argument ?? 0 },
    { criterion: 'Grammar', score: result.grammar?.score ?? result.grammar ?? 0 },
    { criterion: 'Cohesion', score: result.cohesion?.score ?? result.cohesion ?? 0 },
    { criterion: 'Originality', score: result.originality?.score ?? result.originality ?? 0 },
    { criterion: 'Conciseness', score: result.conciseness?.score ?? result.conciseness ?? 0 }
  ]

  return (
    <Card className="border-white/70 bg-white/85">
      <CardHeader>
        <CardTitle className="text-lg">Criteria Radar</CardTitle>
      </CardHeader>
      <CardContent className="h-[320px]">
        <ResponsiveContainer width="100%" height="100%">
          <RechartsRadarChart data={data} outerRadius="68%">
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
          </RechartsRadarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  )
}
