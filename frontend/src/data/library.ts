import data from './examples.json'
import changes from './comparison.json'
import { snapshot, comparison, type Snapshot } from '../contracts'
export const repository = 'https://github.com/HaseebAhmad96/ArchGuard'
export const demo = comparison.parse(changes)
export type Entry = {
  id: string
  name: string
  source: 'Recorded' | 'Synthetic' | 'Imported' | 'Session'
  snapshot: Snapshot
}
const names = {
  combined: 'E-commerce API',
  sessions: 'REST session security',
  lookup: 'PostgreSQL lookups',
  failover: 'Single-server availability',
  previous: 'Order service · v1',
  current: 'Order service · v2',
}
export const library: Entry[] = Object.entries(data).map(([id, item]) => ({
  id,
  name: names[id as keyof typeof names],
  source: item.report.metrics.provider === 'fixture' ? 'Synthetic' : 'Recorded',
  snapshot: snapshot.parse(item),
}))
export const examples = library.slice(0, 4)
export const label = (s: string) => s.replaceAll('_', ' ').replace(/^./, (v) => v.toUpperCase())
