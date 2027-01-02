import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import {
  ArrowUpRight,
  ChevronDown,
  Download,
  GitCompareArrows,
  PencilLine,
  ShieldAlert,
  Database,
  TrendingUp,
  Activity,
  Wallet,
} from 'lucide-react'
import { categories, levels, modes, type Report, type Snapshot } from '../contracts'
import { label, type Entry } from '../data/library'
const icons = {
  security: ShieldAlert,
  database: Database,
  scalability: TrendingUp,
  reliability: Activity,
  cost: Wallet,
}
export function Findings({ report, preview = false }: { report: Report; preview?: boolean }) {
  const [severity, setSeverity] = useState('')
  const [category, setCategory] = useState('')
  const shown = report.findings
    .map((f, i) => ({ f, i }))
    .filter(
      ({ f }) => (!severity || severity === f.severity) && (!category || category === f.category),
    )
    .sort((a, b) => levels.indexOf(a.f.severity) - levels.indexOf(b.f.severity))
  return (
    <>
      {!preview && (
        <>
          <div className="stats">
            {levels.map((l) => (
              <div className={l} key={l}>
                <b>{report.findings.filter((f) => f.severity === l).length}</b>
                {label(l)}
              </div>
            ))}
          </div>
          <div className="row">
            <select
              aria-label="Severity"
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
            >
              <option value="">All severities</option>
              {levels.map((l) => (
                <option value={l} key={l}>
                  {label(l)}
                </option>
              ))}
            </select>
            <select
              aria-label="Category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="">All categories</option>
              {categories.map((l) => (
                <option value={l} key={l}>
                  {label(l)}
                </option>
              ))}
            </select>
          </div>
        </>
      )}
      <div className="findings">
        {preview && (
          <div className="finding headings">
            <span>Finding</span>
            <span>Category</span>
            <span>Severity</span>
          </div>
        )}
        {shown.map(({ f, i }) => {
          const Icon = icons[f.category]
          const judgment = report.verification?.judgments.find((j) => j.index === i)
          return (
            <details key={i}>
              <summary className="finding">
                <strong>
                  <span className="symbol">
                    <Icon size={18} />
                  </span>
                  {f.title}
                </strong>
                <span className="category">{label(f.category)}</span>
                <span className={'pill ' + f.severity}>{label(f.severity)}</span>
                <ChevronDown size={16} />
              </summary>
              <div className="detail stack">
                <blockquote>{f.observation}</blockquote>
                <p>
                  <b>Impact</b> {f.impact}
                </p>
                <p>
                  <b>Severity rationale</b> {f.severity_rationale}
                </p>
                <p>
                  <b>Recommendation</b> {f.recommendation}
                </p>
                <p>
                  <b>Trade-offs</b> {f.trade_offs}
                </p>
                {f.reviewers.length > 0 && <p>Reviewed by {f.reviewers.map(label).join(', ')}</p>}
                <p>
                  <b>Evidence</b>{' '}
                  {f.citations.length
                    ? 'Source metadata matches the catalog. This alone does not establish support.'
                    : 'No validated citation.'}
                </p>
                {f.citations.map((c, j) => (
                  <div key={j}>
                    <a href={c.url} className="link" rel="noreferrer" target="_blank">
                      {c.title} · {c.heading}
                      <ArrowUpRight />
                    </a>
                    <small>
                      {c.document_id} · {c.license} · {c.version} · {c.chunk_id}
                    </small>
                  </div>
                ))}
                <p>
                  <b>Advisory support check</b>{' '}
                  {judgment
                    ? label(judgment.support) +
                      ' · Grounded ' +
                      (judgment.grounded ? 'yes' : 'no') +
                      ' · Consistent ' +
                      (judgment.consistent ? 'yes' : 'no')
                    : 'Unverified'}
                </p>
              </div>
            </details>
          )
        })}
        {!shown.length && (
          <p>
            {report.findings.length
              ? 'No findings match these filters.'
              : 'No findings reported. This does not guarantee a sound design.'}
          </p>
        )}
      </div>
    </>
  )
}
function download(snapshot: Snapshot) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(snapshot)], { type: 'application/json' }),
  )
  const a = document.createElement('a')
  a.href = url
  a.download = 'archguard-snapshot.json'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
export default function ReportPage({ entries }: { entries: Entry[] }) {
  const { id } = useParams()
  const [params] = useSearchParams()
  const from = params.get('from')
  const entry = entries.find((e) => e.id === id)
  if (!entry)
    return (
      <>
        <h1>Reports</h1>
        <p>
          {id ? 'Report unavailable. Import your export on the Compare page. ' : ''}Custom reports
          are cleared on refresh. Export a snapshot to keep it.
        </p>
        <section className="panel stack">
          {entries.map((e) => (
            <Link className="row spread" to={'/reports/' + e.id} key={e.id}>
              {e.name}
              <small>
                {e.source} · {e.snapshot.report.findings.length} findings
              </small>
            </Link>
          ))}
        </section>
      </>
    )
  const { report: r, proposal: p } = entry.snapshot
  const m = r.metrics
  return (
    <>
      <Link className="link" to="/reports">
        ← All reports
      </Link>
      <h1>{entry.name}</h1>
      <div className="row">
        <button className="btn" onClick={() => download(entry.snapshot)}>
          <Download />
          Export JSON
        </button>
        <Link className="btn" to={'/audit?from=' + id}>
          <PencilLine />
          Revise design
        </Link>
        <Link
          className="btn primary"
          to={
            from
              ? '/compare?previous=' + encodeURIComponent(from) + '&current=' + id
              : '/compare?previous=' + id
          }
        >
          <GitCompareArrows />
          Compare
        </Link>
      </div>
      <small>
        {entry.source} report · {modes[r.mode]} · Export includes the proposal. Session data clears
        on refresh.
      </small>
      {entry.source === 'Imported' && (
        <p className="notice">
          Imported reports are untrusted. Their authorship and judgments are unverified.
        </p>
      )}
      {r.status === 'partial' && (
        <p className="notice">Partial review. Some specialists did not complete their work.</p>
      )}
      {r.evidence_gap && (
        <p className="notice">Evidence gap. Retrieval found insufficient relevant material.</p>
      )}
      <section className="panel stack">
        <h2>Summary</h2>
        <p>{r.summary}</p>
        <details>
          <summary>Original proposal</summary>
          <p>{p.description}</p>
          {Object.entries(p.requirements ?? {}).map(
            ([k, v]) =>
              v != null && (
                <p key={k}>
                  {label(k)} · {String(v)}
                </p>
              ),
          )}
        </details>
      </section>
      <section className="panel stack">
        <h2>Prioritized findings</h2>
        {r.possible_duplicates.length > 0 && (
          <p className="notice">
            Possible overlap between{' '}
            {r.possible_duplicates
              .map(([a, b]) => r.findings[a].title + ' and ' + r.findings[b].title)
              .join(', ')}
          </p>
        )}
        <Findings report={r} />
      </section>
      {r.open_questions.length > 0 && (
        <section className="panel stack">
          <h2>Open questions</h2>
          {r.open_questions.map((q, i) => (
            <p key={i}>{q}</p>
          ))}
        </section>
      )}
      <section className="panel stack">
        <h2>Run details</h2>
        <p>
          {m.provider} · {m.model} · {m.prompt_version}
        </p>
        {m.provider !== 'fixture' && (
          <p>
            {m.latency_ms} ms total · {m.input_tokens ?? 'Unknown'} input tokens ·{' '}
            {m.output_tokens ?? 'Unknown'} output tokens · {m.api_attempts} API attempts
          </p>
        )}
        {m.embedding_model && (
          <p>
            {m.embedding_model} · {m.retrieval_ms ?? 'Unknown'} ms retrieval ·{' '}
            {m.included_count ?? 'Unknown'} passages included
          </p>
        )}
        <p>
          Verification · {r.verification?.status ?? 'off'}{' '}
          {r.verification &&
            ' · ' + r.verification.attempts + ' attempts · ' + r.verification.latency_ms + ' ms'}
        </p>
        {r.reviewers.map((s) => (
          <p key={s.role}>
            {label(s.role)} · {s.status} · {s.latency_ms} ms · {s.api_attempts} attempts
          </p>
        ))}
        {r.duplicates_removed > 0 && <p>{r.duplicates_removed} duplicate findings removed</p>}
      </section>
    </>
  )
}
