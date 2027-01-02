// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import Audit from './pages/Audit'
import Compare, { Changes } from './pages/Compare'
import ReportPage, { Findings } from './pages/Report'
import { Route, Routes } from 'react-router-dom'
import { demo, examples, library } from './data/library'
import { proposal, parseImport, states, snapshot, type Capabilities } from './contracts'
import { errorMessage } from './api'
const config: Capabilities = {
  live: true,
  modes: ['single_llm_rag', 'single_llm_advanced'],
  embedding_tokens: 256,
  description_limit: 6000,
  shadow_verification: true,
  comparison: true,
}
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})
it.each(['', '   ', 'a'.repeat(6001)])('rejects invalid description %#', (description) => {
  expect(proposal.safeParse({ description, mode: 'single_llm' }).success).toBe(false)
})
it.each([
  { availability_percent: 0 },
  { expected_users: 1.5 },
  { monthly_budget_usd: -1 },
  { technology_stack: Array(21).fill('a') },
  { peak_requests_per_second: -1 },
])('rejects invalid requirements %#', (requirements) => {
  expect(proposal.safeParse({ description: 'app', mode: 'single_llm', requirements }).success).toBe(
    false,
  )
})
it('validates exports and refuses unknown fields, broken attribution and forged links', () => {
  for (const e of library) expect(parseImport(JSON.stringify(e.snapshot))).toEqual(e.snapshot)
  const copy = structuredClone(examples[1].snapshot)
  expect(() => parseImport(JSON.stringify({ ...copy, extra: true }))).toThrow()
  expect(
    snapshot.safeParse({ ...copy, proposal: { ...copy.proposal, description: 'different' } })
      .success,
  ).toBe(false)
  copy.report.findings[0].citations[0].url = 'https://www.postgresql.org.fake.example/'
  expect(() => parseImport(JSON.stringify(copy))).toThrow()
})
it('disables live requests offline but still fills and resets the form', () => {
  render(
    <MemoryRouter>
      <Audit config={null} onSave={vi.fn()} />
    </MemoryRouter>,
  )
  fireEvent.change(screen.getByLabelText('Load example'), { target: { value: 'lookup' } })
  const text = screen.getByLabelText(/Describe/) as HTMLTextAreaElement
  expect(text.value).toContain('PostgreSQL')
  expect((screen.getByText('Run audit') as HTMLButtonElement).disabled).toBe(true)
  fireEvent.click(screen.getByText('Reset'))
  expect((screen.getByLabelText(/Describe/) as HTMLTextAreaElement).value).toBe('')
})
it('sends tags and advisory flag only on explicit request', async () => {
  const api = vi
    .fn()
    .mockResolvedValue(new Response('{}', { status: 429, headers: { 'Retry-After': '24' } }))
  vi.stubGlobal('fetch', api)
  render(<Audit config={config} onSave={vi.fn()} from={examples[0]} />)
  expect(screen.queryByRole('checkbox')).toBeNull()
  fireEvent.change(screen.getByLabelText('Review mode'), {
    target: { value: 'single_llm_advanced' },
  })
  fireEvent.click(screen.getByRole('checkbox'))
  fireEvent.change(screen.getByLabelText('Technology stack'), {
    target: { value: 'React, Python' },
  })
  fireEvent.click(screen.getByText('Run audit'))
  expect((await screen.findByRole('alert')).textContent).toContain('24 seconds')
  expect(JSON.parse(api.mock.calls[0][1].body)).toMatchObject({
    shadow_verify: true,
    requirements: { technology_stack: ['React', 'Python'] },
  })
  expect(api).toHaveBeenCalledTimes(1)
})
it('cancels a pending request without retrying', async () => {
  const api = vi.fn(
    (_url: string, { signal }: { signal: AbortSignal }) =>
      new Promise((_resolve, reject) =>
        signal.addEventListener('abort', () => reject(new Error())),
      ),
  )
  vi.stubGlobal('fetch', api)
  render(<Audit config={config} onSave={vi.fn()} from={examples[0]} />)
  fireEvent.click(screen.getByText('Run audit'))
  fireEvent.click(screen.getByText('Cancel'))
  expect((await screen.findByRole('alert')).textContent).toContain('Cancelled locally')
  expect(api).toHaveBeenCalledTimes(1)
})
it.each([
  [422, 'token budget'],
  [502, 'provider'],
  [503, 'configuration'],
  [504, 'timed out'],
] as const)('explains HTTP %s', (code, expected) =>
  expect(errorMessage(code, null)).toContain(expected),
)
it('filters by severity and category together', () => {
  render(<Findings report={examples[0].snapshot.report} />)
  fireEvent.change(screen.getByLabelText('Severity'), { target: { value: 'high' } })
  expect(screen.queryByText('Logging raw customer passwords')).toBeNull()
  fireEvent.change(screen.getByLabelText('Category'), { target: { value: 'reliability' } })
  expect(screen.getByText('Orders lost on restart')).toBeTruthy()
  expect(document.querySelectorAll('summary').length).toBe(1)
})
it('keeps partial, provenance and verification warnings visible', () => {
  const e = structuredClone(examples[1])
  e.snapshot.report.status = 'partial'
  e.snapshot.report.evidence_gap = true
  e.snapshot.report.verification = {
    status: 'completed',
    judgments: [{ index: 0, support: 'contradicted', grounded: true, consistent: false }],
    attempts: 1,
    latency_ms: 22,
    input_tokens: 10,
    output_tokens: 20,
    error: null,
  }
  render(
    <MemoryRouter initialEntries={['/reports/sessions']}>
      <Routes>
        <Route path="/reports/:id" element={<ReportPage entries={[e]} />} />
      </Routes>
    </MemoryRouter>,
  )
  expect(screen.getByText(/Partial review/)).toBeTruthy()
  expect(screen.getByText(/Evidence gap/)).toBeTruthy()
  expect(screen.getByText(/Contradicted/)).toBeTruthy()
  expect(screen.getByText(/Source metadata/)).toBeTruthy()
})
it('renders every comparison state, changed requirements and separate advice', () => {
  render(
    <Changes
      report={{
        ...demo,
        requirement_changes: { expected_users: { previous: 10, current: 20 } },
        changes: states.map((status) => ({
          ...demo.changes[0],
          status,
          advice:
            status === 'needs_review'
              ? { change_index: 4, verdict: 'unclear', excerpt: 'check this' }
              : null,
        })),
      }}
    />,
  )
  expect(screen.getByText(/10 → 20/)).toBeTruthy()
  expect(screen.getByText(/Separate advice/)).toBeTruthy()
  expect(document.querySelectorAll('h2')).toHaveLength(6)
})
it('does not send snapshots before explicit comparison and defaults advice off', async () => {
  const api = vi.fn().mockResolvedValue(Response.json(demo))
  vi.stubGlobal('fetch', api)
  render(
    <MemoryRouter>
      <Compare entries={library} config={config} onImport={() => ''} />
    </MemoryRouter>,
  )
  expect(api).not.toHaveBeenCalled()
  fireEvent.click(screen.getByText('Compare reports'))
  await waitFor(() => expect(screen.getByText(/API attempts/)).toBeTruthy())
  expect(JSON.parse(api.mock.calls[0][1].body).verify_ambiguous).toBe(false)
})
