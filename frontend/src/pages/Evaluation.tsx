import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  ResponsiveContainer,
  CartesianGrid,
  LabelList,
} from 'recharts'
import { repository } from '../data/library'
const results = [
  {
    title: 'Issue detection',
    metric: 'Issue F1',
    phase: 5,
    desc: 'Six proposals, seven expected issues. F1 balances precision and recall. The specialists produced 17 findings with six matches.',
    headers: [
      'Review',
      'Complete',
      'Precision',
      'Recall',
      'F1',
      'Median ms',
      'Known tokens',
      'Calls',
    ],
    rows: [
      ['Single LLM', '5/6', 1, 0.857, 0.923, 3844, 5875, 6],
      ['Single + RAG', '6/6', 0.875, 1, 0.933, 2937.5, 10359, 6],
      ['Specialists', '5/6', 0.353, 0.857, 0.5, 6984, 15517, 18],
    ],
    column: 4,
  },
  {
    title: 'Retrieval',
    metric: 'Recall@5',
    phase: 6,
    desc: '36 positive queries with labeled chunks. The last three rows add reranking, source filtering or both to fusion. Reranking raised recall slightly over fusion and increased median latency. All methods retrieved something for all eight negative queries before gating.',
    headers: ['Search', 'Recall@5', 'MRR@5', 'Warm median ms'],
    rows: [
      ['Dense', 0.75, 0.567, 12.44],
      ['BM25', 0.806, 0.678, 8.24],
      ['Fused', 0.861, 0.662, 17.86],
      ['Reranked', 0.875, 0.759, 422.76],
      ['Filtered', 0.875, 0.662, 14.59],
      ['Both', 0.875, 0.759, 384.29],
    ],
    column: 1,
  },
  {
    title: 'Revision tracking',
    metric: 'Status macro-F1',
    phase: 7,
    desc: '32 development pairs. Hybrid matched 13 of 14 expected links. On the eight harder pairs status macro-F1 fell to 0.333 and eight of nine events needed review.',
    headers: ['Matcher', 'Link F1', 'Status macro-F1', 'Review rate'],
    rows: [
      ['Exact', 0.444, 0.633, 0.714],
      ['Semantic', 0.867, 0.839, 0.297],
      ['Hybrid', 0.963, 0.926, 0.425],
    ],
    column: 2,
  },
]
export default function Evaluation() {
  return (
    <>
      <h1>Evaluation</h1>
      <p>
        Development measurements from Phases 5–7. These small sets informed tuning. Held-out
        evaluation is pending. Generation used Groq Free and GPT-OSS 120B.
      </p>
      {results.map((r) => (
        <section className="panel stack" key={r.title}>
          <h2>
            {r.title} <small>Phase {r.phase}</small>
          </h2>
          <p>{r.desc}</p>
          <h4>{r.metric}</h4>
          <div aria-hidden="true">
            <ResponsiveContainer width="100%" height={r.rows.length * 40 + 30}>
              <BarChart
                layout="vertical"
                data={r.rows.map((row) => ({ name: row[0], score: row[r.column] }))}
                margin={{ right: 42 }}
              >
                <CartesianGrid horizontal={false} stroke="var(--line)" />
                <XAxis
                  type="number"
                  domain={[0, 1]}
                  tick={{ fill: 'var(--muted)', fontSize: 12 }}
                />
                <YAxis
                  dataKey="name"
                  type="category"
                  width={90}
                  tick={{ fill: 'var(--text)', fontSize: 12 }}
                />
                <Bar
                  dataKey="score"
                  fill="var(--blue)"
                  radius={4}
                  barSize={16}
                  isAnimationActive={false}
                >
                  <LabelList dataKey="score" position="right" fill="var(--text)" fontSize={12} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="overflow-auto">
            <table aria-label={r.title}>
              <thead>
                <tr>
                  {r.headers.map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {r.rows.map((row) => (
                  <tr key={row[0]}>
                    {row.map((v, i) => (
                      <td key={i}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
      <section className="panel stack">
        <h2>Evidence verification</h2>
        <p>
          Phase 6 initially scored 25 of 30 claims. After retrying one failed batch, all 24
          supplied-passage labels matched. Six missing passages were forced to unverified by code.
          Fixed label order could make the task easier.
        </p>
        <p>
          Advanced single-review issue F1 was 0.857 across six proposals, with five completed
          reports. Advisory verification left F1 unchanged and increased attempts from 6 to 11.
        </p>
        <a
          className="link"
          href={repository + '/blob/efc9279/docs/EVALUATION.md'}
          target="_blank"
          rel="noreferrer"
        >
          Methodology, runs and limitations ↗
        </a>
      </section>
    </>
  )
}
