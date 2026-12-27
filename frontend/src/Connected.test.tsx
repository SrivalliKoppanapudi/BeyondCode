import { render, screen, fireEvent } from '@testing-library/react';
import { expect, test, vi, afterEach } from 'vitest';
import { Connected } from './Connected';
afterEach(() => vi.unstubAllGlobals());
test('R02 R07 moving a plan requires a decision and reloads today', async () => {
  let moved = false;
  const item = {
    title: 'Gym',
    starts_at: '2026-12-27T19:00:00Z',
    ends_at: '2026-12-27T20:00:00Z',
  };
  const later = {
    ...item,
    starts_at: '2026-12-27T21:00:00Z',
    ends_at: '2026-12-27T22:00:00Z',
  };
  const api = vi.fn(async (path: string, init: RequestInit) => {
    if (path.endsWith('decisions'))
      moved = JSON.parse(String(init.body)).decision === 'approve';
    return Response.json(
      path.endsWith('/me')
        ? {
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
            interests: [],
            work_days: [],
          }
        : path.endsWith('/today')
          ? {
              date: '2026-12-27',
              mode: 'work',
              plan: { version: 2, items: [moved ? later : item] },
              habit_progress: [],
              work_notes: [],
              upcoming_reminders: [],
              delivery_status: { limitations: [] },
            }
          : path.endsWith('/proposals')
            ? {
                proposal_id: 'abc',
                plan_version: 2,
                before_snapshot: [item],
                after_snapshot: [later],
                reasons: ['After work'],
              }
            : { items: [] },
    );
  });
  vi.stubGlobal('fetch', api);
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  render(<Connected token="synthetic" logout={() => {}} />);
  fireEvent.click(await screen.findByText('Planner'));
  fireEvent.change(screen.getByLabelText('Busy until'), {
    target: { value: '21:00' },
  });
  fireEvent.click(screen.getByText('Preview changes'));
  expect(await screen.findByText(/After work/)).toBeVisible();
  expect(moved).toBe(false);
  fireEvent.click(screen.getByText('Approve'));
  expect(await screen.findByText(/Plan approved/)).toBeVisible();
  expect(moved).toBe(true);
});
