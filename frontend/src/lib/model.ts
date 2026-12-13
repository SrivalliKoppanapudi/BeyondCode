import type { Note, PlanItem } from './mock-data';
export function goalProgress(completed: number, total: number): number {
  return total > 0 ? Math.min(100, Math.round((completed / total) * 100)) : 0;
}
export type ProposalState = 'ready' | 'stale' | 'conflict' | 'error';
export function waterProgress(logs: number[], target: number) {
  const total = logs.reduce((sum, value) => sum + value, 0);
  return {
    total,
    remaining: Math.max(0, target - total),
    percent: Math.min(100, Math.round((total / target) * 100)),
  };
}
// Deliberately lexical fixture matching. This is not semantic retrieval.
export function searchNotes(notes: Note[], query: string) {
  const terms = query.trim().toLowerCase().split(/\s+/);
  return notes.filter((note) =>
    terms.every((term) =>
      `${note.title} ${note.body} ${note.tags.join(' ')}`
        .toLowerCase()
        .includes(term),
    ),
  );
}
export function decideProposal(
  current: PlanItem[],
  proposed: PlanItem[],
  decision: 'approve' | 'reject',
  state: ProposalState,
) {
  return decision === 'approve' && state === 'ready' ? proposed : current;
}
export function resourceMatches(query: string) {
  return /system|design|cache|typescript|type|learn|^$/i.test(query);
}
