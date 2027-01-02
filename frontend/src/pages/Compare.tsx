import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  CircleCheck,
  CircleHelp,
  CirclePlus,
  GitCompareArrows,
  MinusCircle,
  RefreshCw,
} from 'lucide-react'
import {
  comparison,
  fileLimit,
  parseImport,
  states,
  type Comparison,
  type Snapshot,
  type Capabilities,
} from '../contracts'
import { demo, label, type Entry } from '../data/library'
import { useRequest } from '../api'
import { Status } from '../components/Status'
const icons = {
  resolved: CircleCheck,
  unresolved: MinusCircle,
  new: CirclePlus,
  changed: RefreshCw,
  needs_review: CircleHelp,
}
const sides = ['previous', 'current'] as const
type Side = (typeof sides)[number]
type Props = { entries: Entry[]; config?: Capabilities | null; onImport: (s: Snapshot) => string }
export default function Compare({ entries, config, onImport }: Props) {
  const [params] = useSearchParams()
  const [pair, setPair] = useState({
    previous: params.get('previous') ?? 'previous',
    current: params.get('current') ?? (params.has('previous') ? '' : 'current'),
  })
  const [result, setResult] = useState<Comparison>()
  const [advice, setAdvice] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const request = useRequest()
  const example = pair.previous === 'previous' && pair.current === 'current'
  const previous = entries.find((e) => e.id === pair.previous)
  const current = entries.find((e) => e.id === pair.current)
  function select(side: Side, id: string) {
    setPair({ ...pair, [side]: id })
    setError('')
    request.clear()
    setResult(undefined)
    setAdvice(false)
  }
  async function upload(side: Side, file: File) {
    if (file.size > fileLimit) {
      setError('Snapshot exceeds 256 KiB.')
      return
    }
    setLoading(true)
    try {
      select(side, onImport(parseImport(await file.text())))
    } catch {
      setError(
        'Invalid snapshot. Use an ArchGuard JSON export with matching observations and known sources.',
      )
    } finally {
      setLoading(false)
    }
  }
  function run() {
    if (!previous || !current) return
    setResult(undefined)
    request.run(
      'comparisons',
      {
        previous: previous.snapshot,
        current: current.snapshot,
        verify_ambiguous: advice && !!config?.live,
      },
      (body) => setResult(comparison.parse(body)),
    )
  }
  return (
    <>
      <h1>Compare revisions</h1>
      <p>
        Choose two reports or import JSON exports up to 256 KiB each. Imported reports are
        untrusted. Running a comparison sends both snapshots to the backend.
      </p>
      <fieldset className="columns" disabled={request.busy || loading}>
        {sides.map((side) => {
          const entry = side === 'previous' ? previous : current
          return (
            <section key={side} className="panel stack">
              <label>
                {label(side)} report
                <select value={entry?.id ?? ''} onChange={(e) => select(side, e.target.value)}>
                  <option value="">Select a report</option>
                  {entries.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.name}
                    </option>
                  ))}
                </select>
              </label>
              {entry && (
                <>
                  <p>{entry.snapshot.proposal.description}</p>
                  <Link className="link" to={'/reports/' + entry.id}>
                    View report →
                  </Link>
                </>
              )}
              <label>
                Import {side} JSON
                <input
                  type="file"
                  accept=".json,application/json"
                  onChange={(e) => {
                    const file = e.target.files?.[0]
                    e.target.value = ''
                    if (file) upload(side, file)
                  }}
                />
              </label>
            </section>
          )
        })}
      </fieldset>
      {error && (
        <p role="alert" className="notice">
          {error}
        </p>
      )}
      {config?.live && config.comparison && (
        <label className="row">
          <input
            type="checkbox"
            checked={advice}
            disabled={request.busy}
            onChange={(e) => {
              setAdvice(e.target.checked)
              setResult(undefined)
            }}
          />
          Send ambiguous excerpts to Groq for optional advice. Keep confidential data out.
        </label>
      )}
      <div className="row">
        {config?.comparison && (
          <button
            className="btn primary"
            disabled={!previous || !current || request.busy || loading}
            onClick={run}
          >
            <GitCompareArrows />
            Compare reports
          </button>
        )}
        {previous && (
          <Link className="btn" to={'/audit?from=' + previous.id}>
            Revise previous design
          </Link>
        )}
        {!example && (
          <button
            className="link"
            disabled={request.busy || loading}
            onClick={() => {
              setPair({ previous: 'previous', current: 'current' })
              setResult(undefined)
              setAdvice(false)
              setError('')
              request.clear()
            }}
          >
            Load example
          </button>
        )}
      </div>
      {!config?.comparison && (
        <p className="notice">
          Custom comparison requires the API with local MiniLM. The saved example works offline.
        </p>
      )}
      <Status request={request} />
      {result ? (
        <Changes report={result} />
      ) : (
        example &&
        !request.busy &&
        !request.error && (
          <>
            <small>Saved synthetic example · precomputed locally</small>
            <Changes report={demo} saved />
          </>
        )
      )}
    </>
  )
}
export function Changes({ report: r, saved = false }: { report: Comparison; saved?: boolean }) {
  return (
    <>
      <section className="panel stack">
        <h2>Risk changes</h2>
        <div className="row">
          {states.map((s) => {
            const Icon = icons[s]
            return (
              <span key={s} className={'tag ' + s}>
                <Icon size={16} />
                {label(s)} · {r.summary[s]}
              </span>
            )
          })}
        </div>
        {r.warnings.map((w, i) => (
          <p key={i}>{w}</p>
        ))}
        {Object.entries(r.requirement_changes).map(([k, v]) => (
          <p key={k}>
            {label(k)} · {String(v.previous ?? 'Unspecified')} →{' '}
            {String(v.current ?? 'Unspecified')}
          </p>
        ))}
        {!saved && (
          <small>
            {r.metrics.comparison_latency_ms} ms · {r.metrics.api_attempts} API attempts · Advice{' '}
            {label(r.metrics.verification)}
          </small>
        )}
      </section>
      {r.changes.map((c, i) => {
        const Icon = icons[c.status]
        return (
          <section key={i} className="panel stack">
            <h2 className={c.status}>
              <Icon />
              {label(c.status)} {c.severity_change && <small>Severity {c.severity_change}</small>}
            </h2>
            <p>{c.reason}</p>
            <div className="columns">
              {sides.map((s) => {
                const f = c[s]?.finding
                const excerpt = s === 'previous' ? c.previous_excerpt : c.current_excerpt
                return (
                  <div className="stack" key={s}>
                    <h4>{s}</h4>
                    {f ? (
                      <>
                        <strong>{f.title}</strong>
                        <span className={'pill ' + f.severity}>{label(f.severity)}</span>
                      </>
                    ) : (
                      <small>No matching finding</small>
                    )}
                    {excerpt && <blockquote>{excerpt}</blockquote>}
                  </div>
                )
              })}
            </div>
            {c.advice && (
              <p className="notice">
                Separate advice · {label(c.advice.verdict)} · {c.advice.excerpt}
              </p>
            )}
          </section>
        )
      })}
    </>
  )
}
