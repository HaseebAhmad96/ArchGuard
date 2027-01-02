import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, LockKeyhole, RotateCcw, X } from 'lucide-react'
import {
  proposal,
  snapshot,
  modes,
  type Capabilities,
  type Mode,
  type Snapshot,
} from '../contracts'
import { library, type Entry } from '../data/library'
import { useRequest } from '../api'
import { Status } from '../components/Status'

type Props = {
  config?: Capabilities | null
  from?: Entry
  onSave: (s: Snapshot, previous?: string) => void
}
const fields = [
  ['expected_users', 'Expected users'],
  ['peak_requests_per_second', 'Peak requests / second'],
  ['monthly_budget_usd', 'Monthly budget (USD)'],
  ['availability_percent', 'Availability (%)'],
] as const
export default function Audit({ from, config, onSave }: Props) {
  const [seed, load] = useState(from)
  const [version, bump] = useState(0)
  const request = useRequest()
  function reset(e?: Entry) {
    load(e)
    bump(version + 1)
    request.clear()
  }
  return (
    <>
      <div className="row spread">
        <h1>New audit</h1>
        <div className="row">
          <select
            disabled={request.busy}
            aria-label="Load example"
            value=""
            onChange={(e) => reset(library.find((item) => item.id === e.target.value))}
          >
            <option value="" disabled>
              Load example
            </option>
            {library.map((e) => (
              <option key={e.id} value={e.id}>
                {e.name}
              </option>
            ))}
          </select>
          <button className="btn" disabled={request.busy} onClick={() => reset()}>
            <RotateCcw /> Reset
          </button>
        </div>
      </div>
      <Editor key={version} from={seed} config={config} onSave={onSave} request={request} />
    </>
  )
}
function Editor({
  from,
  config,
  onSave,
  request,
}: Props & { request: ReturnType<typeof useRequest> }) {
  const initial = from?.snapshot.proposal
  const req = initial?.requirements
  const [description, setDescription] = useState(initial?.description ?? '')
  const [stack, setStack] = useState(req?.technology_stack ?? [])
  const [tag, setTag] = useState('')
  const [mode, choose] = useState<Mode>(initial?.mode ?? 'single_llm_rag')
  const [error, setError] = useState('')
  const advanced = mode.endsWith('advanced')
  const enabled = config?.modes.includes(mode)
  const limit = config?.description_limit ?? 6000
  function tags() {
    return [
      ...new Set([
        ...stack,
        ...tag
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      ]),
    ]
  }
  function add() {
    if (tags().length > 20 || tags().some((s) => s.length > 100)) {
      setError('Use up to 20 technologies with at most 100 characters each.')
      return
    }
    setStack(tags())
    setTag('')
    setError('')
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!enabled || request.busy) return
    const form = new FormData(event.currentTarget)
    const numeric = Object.fromEntries(
      fields.map(([key]) => [key, form.get(key) ? Number(form.get(key)) : null]),
    )
    const result = proposal.safeParse({
      description,
      mode,
      shadow_verify: advanced && form.has('verify'),
      requirements: {
        ...numeric,
        application_type: form.get('application_type') || null,
        technology_stack: tags().length ? tags() : null,
        performance_requirements: form.get('performance_requirements') || null,
      },
    })
    if (!result.success) {
      const issue = result.error.issues[0]
      setError('Check ' + issue.path.join(' › ') + '. ' + issue.message)
      return
    }
    setError('')
    request.run('audits', result.data, (body) =>
      onSave(snapshot.parse({ proposal: result.data, report: body }), from?.id),
    )
  }
  return (
    <form className="stack" onSubmit={submit}>
      {!config?.live && (
        <p className="notice">
          {config === undefined
            ? 'Checking configuration…'
            : config === null
              ? 'API offline.'
              : 'Live audits are disabled.'}{' '}
          You can edit a draft or <Link to="/examples">explore recorded reports</Link>.
        </p>
      )}
      <fieldset disabled={request.busy} className="stack">
        <div className="panel stack">
          <h2>Architecture</h2>
          <label>
            Describe your design
            <textarea
              required
              rows={6}
              placeholder="Describe services, data flows, deployment and known constraints…"
              value={description}
              maxLength={limit}
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>
          <small className="row spread">
            <span>Drafts are cleared when you leave this page.</span>
            {description.length} / {limit}
          </small>
          <label>
            Application type
            <input
              name="application_type"
              defaultValue={req?.application_type ?? ''}
              maxLength={100}
              placeholder="e.g. Marketplace API"
            />
          </label>
          <div>
            <label>
              Technology stack
              <input
                value={tag}
                onChange={(e) => setTag(e.target.value)}
                onBlur={add}
                placeholder="Enter a technology and press Enter or comma"
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ',') {
                    e.preventDefault()
                    add()
                  }
                }}
              />
            </label>
            <div className="row">
              {stack.map((t) => (
                <button
                  key={t}
                  className="tag"
                  type="button"
                  aria-label={'Remove ' + t}
                  onClick={() => setStack(stack.filter((s) => s !== t))}
                >
                  {t}
                  <X size={14} />
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="panel stack">
          <h2>
            Requirements <small>Optional</small>
          </h2>
          <div className="columns">
            {fields.map(([key, text]) => (
              <label key={key}>
                {text}
                <input
                  type="number"
                  name={key}
                  min={0}
                  step={key === 'expected_users' ? 1 : 'any'}
                  max={key === 'availability_percent' ? 100 : undefined}
                  defaultValue={req?.[key] ?? ''}
                  placeholder="Unspecified"
                />
              </label>
            ))}
          </div>
          <label>
            Performance requirements
            <textarea
              name="performance_requirements"
              rows={2}
              maxLength={500}
              defaultValue={req?.performance_requirements ?? ''}
              placeholder="e.g. 95% of searches should finish in 200 ms"
            />
          </label>
        </div>
        <div className="panel stack">
          <h2>Review settings</h2>
          <label>
            Review mode
            <select value={mode} onChange={(e) => choose(e.target.value as Mode)}>
              {Object.entries(modes).map(([id, name]) => (
                <option key={id} value={id}>
                  {name}
                  {id === 'single_llm_rag'
                    ? ' · Recommended'
                    : id.includes('advanced')
                      ? ' · Experimental'
                      : ''}
                </option>
              ))}
            </select>
          </label>
          <p>
            {mode.startsWith('multi')
              ? 'Three specialists share the request budget. Partial reports are possible.'
              : 'One reviewer examines the entire proposal.'}{' '}
            {mode === 'single_llm'
              ? 'No documentation is retrieved.'
              : 'Keep the proposal and requirements concise. The embedding window is ' +
                (config?.embedding_tokens ?? '256 or 512') +
                ' tokens including formatting. The server checks the exact size.'}
          </p>
          {advanced && (
            <label className="row">
              <input type="checkbox" disabled={!config?.shadow_verification} name="verify" />
              Check evidence support with an extra advisory call
            </label>
          )}
          {config?.live && !enabled && (
            <p className="notice">
              This mode needs additional local resources. Choose another mode or check model and
              database setup.
            </p>
          )}
          <p className="row">
            <LockKeyhole size={16} /> Live reviews send your input to Groq. Omit secrets and
            confidential data.
          </p>
          <button
            className="btn primary"
            disabled={!enabled || request.busy || !description.trim()}
          >
            Run audit <ArrowRight />
          </button>
        </div>
      </fieldset>
      {error && (
        <p role="alert" className="notice">
          {error}
        </p>
      )}
      <Status request={request} />
    </form>
  )
}
