import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { expect, test, vi, afterEach } from 'vitest';
import { Connected } from './Connected';
import { Auth } from './Auth';
import type { SupabaseClient } from '@supabase/supabase-js';
afterEach(() => vi.unstubAllGlobals());
test('R03 clarification, preview and refusal cannot create a reminder', async () => {
  const writes: string[] = [];
  let response: object = { status: 'needs_clarification', text: 'What time?' };
  const api = vi.fn(async (url: string, init: RequestInit) => {
    if (url.endsWith('/me'))
      return Response.json({
        timezone: 'UTC',
        interests: [],
        work_days: [0],
        ai_consent_at: 'today',
        bedtime: '23:00',
        work_start: '09:00',
        work_end: '18:00',
      });
    if (url.endsWith('/today'))
      return Response.json({
        date: '2026-12-27',
        mode: 'personal',
        plan: { version: 1, items: [] },
        habit_progress: [
          { habit_id: 'h', kind: 'daily', title: 'Seeds', completed: true },
        ],
        work_notes: [],
        upcoming_reminders: [
          {
            id: 'alarm',
            definition_id: 'def',
            due_at: '2026-12-27T22:00:00Z',
            version: 1,
          },
        ],
        delivery_status: { limitations: [] },
      });
    if (url.endsWith('/assistant/messages')) return Response.json(response);
    if (init.method === 'POST') {
      writes.push(url);
      return Response.json({});
    }
    return Response.json({ items: [{ id: 'def', title: 'Dinner' }] });
  });
  vi.stubGlobal('fetch', api);
  vi.stubGlobal('matchMedia', () => ({ matches: true }));
  const confirm = vi.fn(() => false);
  vi.stubGlobal('confirm', confirm);
  render(<Connected token="synthetic" logout={() => {}} />);
  expect(await screen.findByText('Mark done')).toBeDisabled();
  expect(screen.getByText(/Dinner/)).toBeVisible();
  fireEvent.click(screen.getByText('Assistant'));
  async function send(label: string) {
    const button = screen.getByText('Send');
    await waitFor(() => expect(button).toBeEnabled());
    fireEvent.change(screen.getByLabelText(label), {
      target: { value: 'Soak almonds at 10 PM' },
    });
    fireEvent.click(button);
    await waitFor(() => expect(button).toBeEnabled());
  }
  await send('Message');
  expect(screen.getByText('What time?')).toBeVisible();
  response = { status: 'reminder', action_id: 'action', text: 'Soak almonds' };
  await send('Clarification');
  expect(writes).toEqual([]);
  expect(screen.getByText('Cancelled')).toBeVisible();
  confirm.mockReturnValue(true);
  for (const status of ['reminder', 'habit', 'journal', 'memory']) {
    response = { status, action_id: 'action', habit_id: 'h', text: 'sample' };
    await send('Message');
  }
  expect(writes).toEqual([
    '/api/v1/reminders',
    '/api/v1/habit-logs',
    '/api/v1/work-notes',
    '/api/v1/memories',
  ]);
  response = { status: 'answer', items: [] };
  await send('Message');
  expect(screen.getByText('No matching sources.')).toBeVisible();
  fireEvent.click(screen.getByText('Settings'));
  expect(screen.getByLabelText(/Send assistant messages/)).toBeChecked();
});
test('R01 registration requires verification and exposes no private dashboard', async () => {
  const signUp = vi
    .fn()
    .mockResolvedValue({ data: { session: null }, error: null });
  const client = {
    auth: {
      signUp,
      onAuthStateChange: (cb: (event: string, session: null) => void) => {
        cb('INITIAL_SESSION', null);
        return { data: { subscription: { unsubscribe: vi.fn() } } };
      },
    },
  } as unknown as SupabaseClient;
  render(<Auth client={client} />);
  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: 'fixture@example.invalid' },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'synthetic' },
  });
  fireEvent.click(screen.getByText('Create account'));
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Check your email',
  );
  expect(screen.queryByText('Planner')).toBeNull();
});
test('R02 retry guidance keeps private data closed on failed load', async () => {
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  vi.stubGlobal('fetch', async () => Response.json({}, { status: 503 }));
  render(<Connected token="synthetic" logout={() => {}} />);
  expect(await screen.findByText(/Could not load/)).toBeVisible();
  expect(screen.queryByText('Journal')).toBeNull();
});
