import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  ArrowUpRight,
  Boxes,
  ChartNoAxesCombined,
  Database,
  Files,
  GitCompareArrows,
  KeyRound,
  ScanLine,
  Server,
  ShoppingCart,
} from 'lucide-react'
import { examples, repository } from '../data/library'
import { Findings } from './Report'
const icons = [ShoppingCart, KeyRound, Database, Server]
export function Home() {
  const [selected, setSelected] = useState(0)
  const entry = examples[selected]
  const Icon = icons[selected]
  return (
    <>
      <section className="hero">
        <div>
          <div className="eyebrow">
            <ScanLine size={16} /> AI architecture audit
          </div>
          <h1>
            Review your architecture
            <br />
            <span>before you build it.</span>
          </h1>
          <p>
            Spot design risks, check the evidence and compare revisions against your requirements.
          </p>
          <div className="row">
            <Link className="btn primary" to="/audit">
              Start audit <ArrowRight />
            </Link>
            <Link className="btn" to="/examples">
              <Files /> Explore examples
            </Link>
          </div>
        </div>
        <img
          src="/architecture.svg"
          alt="A shield above connected application servers and a database"
        />
      </section>
      <section className="panel preview">
        <div className="row spread">
          <h2>Audit preview</h2>
          <div className="row">
            <span className="hint">Recorded example</span>
            <label className="sample">
              <Icon size={16} />
              <select
                value={selected}
                aria-label="Preview example"
                onChange={(e) => setSelected(Number(e.target.value))}
              >
                {examples.map((e, i) => (
                  <option key={e.id} value={i}>
                    {e.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>
        <Findings key={entry.id} report={entry.snapshot.report} preview />
        <Link className="link" to={'/reports/' + entry.id}>
          Open full report <ArrowRight />
        </Link>
      </section>
      <section className="panel row spread">
        <h2>
          <ChartNoAxesCombined /> Development results
        </h2>
        <Link className="link" to="/evaluation">
          View evaluation <ArrowRight />
        </Link>
        <div className="stats w-full">
          {[
            ['0.933', 'Single LLM + RAG · issue F1', '6 proposals'],
            ['0.875', 'Reranked recall@5', '36 positive queries'],
            ['0.926', 'Hybrid status macro-F1', '32 revision pairs'],
          ].map(([v, name, n]) => (
            <div key={name}>
              <b>{v}</b>
              {name}
              <small>{n}</small>
            </div>
          ))}
        </div>
      </section>
    </>
  )
}
export function Examples() {
  return (
    <>
      <h1>Examples</h1>
      <p>Explore saved audits of synthetic designs. Opening an example uses no API quota.</p>
      <div className="columns">
        {examples.map((e, i) => {
          const Icon = icons[i]
          return (
            <section className="panel stack" key={e.id}>
              <h2>
                <Icon />
                {e.name}
              </h2>
              <p className="grow">{e.snapshot.proposal.description}</p>
              <div className="row">
                <Link className="btn" to={'/reports/' + e.id}>
                  View report <ArrowRight />
                </Link>
                <Link className="link" to={'/audit?from=' + e.id}>
                  Edit proposal
                </Link>
              </div>
            </section>
          )
        })}
      </div>
      <section className="panel stack">
        <h2>
          <GitCompareArrows />
          Order service revisions
        </h2>
        <p>
          Follow a backup fix, a remaining database issue and a new logging risk through two
          synthetic reports.
        </p>
        <Link className="link" to="/compare">
          Inspect comparison <ArrowRight />
        </Link>
      </section>
    </>
  )
}
export function About() {
  return (
    <>
      <h1>About ArchGuard</h1>
      <p>Decision support for engineers reviewing proposed web applications, APIs and databases.</p>
      <section className="panel stack">
        <h2>
          <Boxes />
          How a review works
        </h2>
        <p>
          FastAPI validates the proposal. A single reviewer or three LangGraph specialists assess
          the design using GPT-OSS 120B on Groq Free. Retrieval can add passages from OWASP,
          PostgreSQL and Kubernetes documentation.
        </p>
        <p>
          Basic retrieval uses dense search in pgvector. Advanced retrieval combines semantic
          matches with keyword search, then reranks passages locally. Optional verification checks
          support separately. Revision tracking uses MiniLM and rules.
        </p>
        <h2>Limits and privacy</h2>
        <p>
          Findings can be incomplete or incorrect. Check each claim against its source. Live audits
          send your input to Groq. Never include secrets or confidential information. Reports stay
          in tab memory until reload. Exported files contain the full proposal and report.
        </p>
        <a className="link" href={repository} target="_blank" rel="noreferrer">
          Source code and setup <ArrowUpRight />
        </a>
        <a
          className="link"
          href={repository + '/tree/main/knowledge'}
          target="_blank"
          rel="noreferrer"
        >
          Knowledge sources and licenses <ArrowUpRight />
        </a>
        {import.meta.env.PROD && (
          <a className="link" href="/licenses.txt">
            Frontend dependency licenses
          </a>
        )}
      </section>
    </>
  )
}
