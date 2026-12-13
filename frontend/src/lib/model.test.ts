import { describe, it, expect } from 'vitest';
import {
  waterProgress,
  searchNotes,
  decideProposal,
  goalProgress,
} from './model';
import { notes, initialPlan, revisedPlan } from './mock-data';
describe('R09 goal progress', () => {
  it('handles partial, complete and unconfigured roadmaps', () => {
    expect(goalProgress(3, 9)).toBe(33);
    expect(goalProgress(12, 9)).toBe(100);
    expect(goalProgress(0, 0)).toBe(0);
  });
});
describe('R05 hydration', () => {
  it('clamps remaining amount and supports undone logs', () => {
    expect(waterProgress([250, 250], 1000)).toEqual({
      total: 500,
      remaining: 500,
      percent: 50,
    });
    expect(waterProgress([1250], 1000).remaining).toBe(0);
    expect(waterProgress([], 1000).total).toBe(0);
  });
});
describe('R12 simulated journal search', () => {
  it('returns source notes and abstains on no match', () => {
    expect(searchNotes(notes, 'latency')[0]?.id).toBe('n1');
    expect(searchNotes(notes, 'astronomy')).toEqual([]);
    expect(searchNotes(notes, '')).toEqual(notes);
  });
});
describe('R07 preview approval', () => {
  it('shows a chronological conflict-free revision without losing activities or flexible duration', () => {
    const minutes = (time: string) =>
      Number(time.slice(0, 2)) * 60 + Number(time.slice(3));
    for (const [index, item] of revisedPlan.entries()) {
      const previous = revisedPlan[index - 1];
      if (previous)
        expect(minutes(item.time)).toBeGreaterThanOrEqual(
          minutes(previous.end),
        );
      const source = initialPlan.find((original) => original.id === item.id);
      expect(source).toBeDefined();
      if (source?.fixed || source?.completed) expect(item).toEqual(source);
      if (source && item.id !== 'build')
        expect(minutes(item.end) - minutes(item.time)).toBe(
          minutes(source.end) - minutes(source.time),
        );
    }
    expect(revisedPlan).toHaveLength(initialPlan.length);
  });
  it('retains original on rejection or invalid proposal', () => {
    expect(decideProposal(initialPlan, revisedPlan, 'reject', 'ready')).toEqual(
      initialPlan,
    );
    expect(
      decideProposal(initialPlan, revisedPlan, 'approve', 'stale'),
    ).toEqual(initialPlan);
    expect(
      decideProposal(initialPlan, revisedPlan, 'approve', 'conflict'),
    ).toEqual(initialPlan);
    expect(
      decideProposal(initialPlan, revisedPlan, 'approve', 'ready'),
    ).toEqual(revisedPlan);
  });
});
