import { z } from 'zod'
import sources from '../../knowledge/sources.json'

export const modes = {
  single_llm_rag: 'Single LLM + RAG',
  single_llm: 'Single LLM',
  multi_agent_rag: 'Specialists + RAG',
  single_llm_advanced: 'Single LLM + advanced RAG',
  multi_agent_advanced: 'Specialists + advanced RAG',
}
export type Mode = keyof typeof modes
const mode = z.enum(Object.keys(modes) as Mode[])
const count = z.int().nonnegative()
const text = (limit = 800) => z.string().trim().min(1).max(limit)
export const capabilities = z.strictObject({
  live: z.boolean(),
  modes: z.array(mode),
  comparison: z.boolean(),
  shadow_verification: z.boolean(),
  description_limit: count,
  embedding_tokens: count,
})
export type Capabilities = z.infer<typeof capabilities>
export const proposal = z
  .strictObject({
    mode,
    description: text(6000),
    requirements: z
      .strictObject({
        application_type: text(100).nullish(),
        expected_users: count.nullish(),
        peak_requests_per_second: z.number().nonnegative().nullish(),
        monthly_budget_usd: z.number().nonnegative().nullish(),
        availability_percent: z.number().positive().max(100).nullish(),
        technology_stack: z.array(text(100)).max(20).nullish(),
        performance_requirements: text(500).nullish(),
      })
      .nullish(),
    shadow_verify: z.boolean().optional(),
  })
  .refine((p) => !p.shadow_verify || p.mode.endsWith('advanced'))
export type Proposal = z.infer<typeof proposal>
export const levels = ['critical', 'high', 'medium', 'low'] as const
export const categories = ['security', 'scalability', 'database', 'reliability', 'cost'] as const
const role = z.enum(['security', 'scalability_database', 'reliability_cost'])
const citation = z
  .strictObject({
    document_id: text(),
    chunk_id: text(),
    heading: z.string(),
    title: text(),
    license: text(),
    version: text(),
    sha256: text(),
    url: z.string(),
  })
  .refine(
    (c) =>
      sources.some(
        (s) =>
          s.id === c.document_id &&
          s.title === c.title &&
          s.url === c.url &&
          s.version === c.version &&
          s.sha256 === c.sha256 &&
          s.license === c.license,
      ),
    'Unknown citation',
  )
const finding = z
  .strictObject({
    title: text(),
    observation: text(),
    severity_rationale: text(),
    impact: text(),
    recommendation: text(),
    trade_offs: text(),
    severity: z.enum(levels),
    category: z.enum(categories),
    reviewers: z.array(role).max(3),
    evidence_status: z.enum(['unverified', 'citation_validated']),
    citations: z.array(citation).max(9),
  })
  .refine(
    (f) =>
      f.citations.length > 0 === (f.evidence_status === 'citation_validated') &&
      new Set(f.reviewers).size === f.reviewers.length,
  )
export type Finding = z.infer<typeof finding>
const usage = { input_tokens: count.nullable(), output_tokens: count.nullable() }
const stats = { ...usage, latency_ms: count, error: z.string().nullable() }
const retrieval = {
  retrieval_ms: count.nullable(),
  retrieved_count: count.nullable(),
  included_count: count.nullable(),
}
const reviewer = z.strictObject({
  ...stats,
  ...retrieval,
  role,
  status: z.enum(['completed', 'failed', 'skipped']),
  api_attempts: count,
  summary: z.string().nullable(),
})
const judgment = z.strictObject({
  index: count,
  grounded: z.boolean(),
  consistent: z.boolean(),
  support: z.enum([
    'supported',
    'partially_supported',
    'unsupported',
    'contradicted',
    'unverified',
  ]),
})
const report = z.strictObject({
  mode,
  summary: text(1000),
  status: z.enum(['completed', 'partial']),
  metrics: z.strictObject({
    ...usage,
    ...retrieval,
    embedding_model: z.string().nullable(),
    provider: text(),
    model: text(),
    prompt_version: text(),
    latency_ms: count,
    api_attempts: count,
  }),
  findings: z.array(finding).max(6),
  open_questions: z.array(text(400)).max(6),
  reviewers: z.array(reviewer).max(3),
  evidence_gap: z.boolean(),
  duplicates_removed: count,
  possible_duplicates: z.array(z.tuple([count, count])).max(15),
  verification: z
    .strictObject({
      ...stats,
      status: z.enum(['completed', 'unverified']),
      attempts: count,
      judgments: z.array(judgment).max(6),
    })
    .nullable(),
})
export const snapshot = z
  .strictObject({ proposal, report })
  .refine(
    ({ proposal: p, report: r }) =>
      p.mode === r.mode &&
      (!r.verification ||
        (r.verification.status === 'completed'
          ? r.verification.judgments.length === r.findings.length &&
            r.verification.judgments.every((j, i) => j.index === i)
          : r.verification.judgments.length === 0)) &&
      r.findings.every((f) => p.description.includes(f.observation)) &&
      r.possible_duplicates.every(([a, b]) => a < b && b < r.findings.length) &&
      new Set(r.reviewers.map((s) => s.role)).size === r.reviewers.length &&
      new TextEncoder().encode(JSON.stringify(r)).length <= 128000,
  )
export type Snapshot = z.infer<typeof snapshot>
export type Report = Snapshot['report']
export const states = ['resolved', 'unresolved', 'changed', 'new', 'needs_review'] as const
const side = z.strictObject({ index: count, id: text(), finding }).nullable()
const value = z.union([z.string(), z.number(), z.array(z.string()), z.null()])
export const comparison = z.strictObject({
  summary: z.record(z.enum(states), count),
  warnings: z.array(z.string()),
  requirement_changes: z.record(z.string(), z.strictObject({ previous: value, current: value })),
  changes: z
    .array(
      z.strictObject({
        previous: side,
        current: side,
        status: z.enum(states),
        reason: text(),
        previous_excerpt: z.string().nullable(),
        current_excerpt: z.string().nullable(),
        severity_change: z.enum(['increased', 'decreased', 'unchanged']).nullable(),
        advice: z
          .strictObject({
            change_index: count,
            verdict: z.enum(['possible_fix', 'still_present', 'unclear']),
            excerpt: z.string(),
          })
          .nullable(),
      }),
    )
    .max(12),
  metrics: z.strictObject({
    ...usage,
    comparison_latency_ms: count,
    api_attempts: count,
    verification: text(),
  }),
})
export type Comparison = z.infer<typeof comparison>
export function parseImport(raw: string) {
  try {
    return snapshot.parse(JSON.parse(raw))
  } catch {
    throw new Error(
      'Invalid snapshot. Use an unmodified ArchGuard export with matching observations and known sources.',
    )
  }
}
export const fileLimit = 256 * 1024
