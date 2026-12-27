import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { expect, test, vi, afterEach } from 'vitest';
import { Sandbox } from './Sandbox';
afterEach(() => vi.unstubAllGlobals());
test('R01 R05 R06 R08 R13 sandbox onboards and commits only confirmed actions', async () => {
  let onboard = false,
    personal = false,
    water = false,
    saved = false,
    note = false;
  const api = vi.fn(async (url: string, init: RequestInit) => {
    const path = url.replace('/api/v1', '');
    if (path === '/sandbox/session') return Response.json({ token: 'fixture' });
    if (path === '/me' && !onboard) return Response.json({}, { status: 404 });
    if (path === '/onboarding') onboard = true;
    if (path === '/mode') personal = !personal;
    if (path === '/me')
      return Response.json({
        timezone: 'UTC',
        interests: ['Guitar'],
        work_days: [1],
        preferences_version: 1,
      });
    if (path === '/today')
      return Response.json({
        date: '2026-12-27',
        mode: personal ? 'personal' : 'work',
        plan: { version: 1, items: [] },
        habit_progress: [
          {
            habit_id: 'h',
            title: 'Water',
            kind: 'hydration',
            logged_ml: water ? 200 : 0,
            target_ml: 600,
            remaining_ml: water ? 400 : 600,
          },
        ],
        work_notes: note
          ? [{ id: 'n', body: 'Reviewed code', version: 1 }]
          : [],
        upcoming_reminders: [],
        delivery_status: { limitations: [] },
      });
    if (path === '/habit-logs') {
      water = true;
      return Response.json({ log: { id: 'w', version: 1 } });
    }
    if (path.startsWith('/habit-logs/w?')) {
      water = false;
      return new Response(null, { status: 204 });
    }
    if (path === '/work-notes') note = true;
    if (path === '/journal/summaries')
      return Response.json({ text: 'Summary of recorded notes' });
    if (path === '/memories' && init.method === 'POST') saved = true;
    if (path.startsWith('/memories/m?')) saved = false;
    if (path === '/memories')
      return Response.json({
        items: saved
          ? [{ id: 'm', version: 1, content: 'Evening reading' }]
          : [],
      });
    if (path === '/resources/search')
      return Response.json({
        items: [
          {
            source_id: 'r',
            url: 'https://docs.python.org/3/tutorial/',
            title: 'Python',
            excerpt: 'Learn programming',
          },
        ],
      });
    return Response.json({ items: [] });
  });
  vi.stubGlobal('fetch', api);
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  vi.stubGlobal('confirm', () => true);
  render(<Sandbox />);
  async function click(name: string) {
    const button = await screen.findByRole('button', { name });
    await waitFor(() => expect(button).toBeEnabled());
    fireEvent.click(button);
  }
  function fill(label: string, value: string) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  }
  await click('Open sandbox');
  await click('Save preferences');
  await click('Clock out');
  expect(await screen.findByText(/Optional.*Guitar/)).toBeVisible();
  await click('Resume work');
  await click('Routines');
  await click('Log serving');
  expect(await screen.findByText(/400 ml remaining/)).toBeVisible();
  await click('Undo last log');
  expect(await screen.findByText(/600 ml remaining/)).toBeVisible();
  await click('Journal');
  fill('Work note', 'Reviewed code');
  await click('Save note');
  await click('Summarize through today');
  expect(await screen.findByText('Summary of recorded notes')).toBeVisible();
  await click('Memory');
  fill('Memory', 'Evening reading');
  await click('Review memory');
  await click('Forget');
  await waitFor(() => expect(screen.queryByText('Forget')).toBeNull());
  await click('Assistant');
  fill('Find free resources', 'Python');
  await click('Search');
  expect(await screen.findByRole('link', { name: 'Python' })).toHaveAttribute(
    'href',
    'https://docs.python.org/3/tutorial/',
  );
  await click('Sign out');
  expect(screen.queryByText('Planner')).toBeNull();
});
test('R11 unavailable session leaves sandbox closed', async () => {
  vi.stubGlobal('fetch', async () => new Response(null, { status: 503 }));
  render(<Sandbox />);
  fireEvent.click(screen.getByText('Open sandbox'));
  expect(await screen.findByRole('alert')).toBeVisible();
});
