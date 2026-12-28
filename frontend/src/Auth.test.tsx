import { render, screen, fireEvent, act } from '@testing-library/react';
import { test, vi, expect } from 'vitest';
import { Auth } from './Auth';
import type { SupabaseClient } from '@supabase/supabase-js';
test('R01 restored sessions send the current bearer and sign-out clears private records', async () => {
  type Login = { user: { id: string }; access_token: string };
  let update: (name: string, session: Login | null) => void;
  const client = {
    auth: {
      onAuthStateChange: (cb: typeof update) => {
        update = cb;
        cb('INITIAL_SESSION', {
          user: { id: 'first' },
          access_token: 'initial',
        });
        return { data: { subscription: { unsubscribe: vi.fn() } } };
      },
      signOut: async () => {
        update('SIGNED_OUT', null);
        return { error: null };
      },
    },
  } as unknown as SupabaseClient;
  const api = vi.fn(async (path: string, init: RequestInit) => {
    const key = new Headers(init.headers).get('Authorization');
    if (path.endsWith('/me'))
      return Response.json({ timezone: 'UTC', interests: [] });
    if (path.endsWith('/today'))
      return Response.json({
        date: '2026-12-27',
        mode: 'work',
        plan: { version: 1, items: [] },
        habit_progress: [],
        work_notes: [
          {
            id: 'sample',
            body: key === 'Bearer initial' ? 'First note' : 'Updated note',
          },
        ],
        upcoming_reminders: [],
        delivery_status: { limitations: [] },
      });
    return Response.json({ items: [] });
  });
  vi.stubGlobal('fetch', api);
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  try {
    render(<Auth client={client} />);
    expect(await screen.findByText('First note')).toBeVisible();
    act(() =>
      update('TOKEN_REFRESHED', {
        user: { id: 'first' },
        access_token: 'renewed',
      }),
    );
    expect(await screen.findByText('Updated note')).toBeVisible();
    expect(
      new Headers(api.mock.calls.at(-1)?.[1].headers).get('Authorization'),
    ).toBe('Bearer renewed');
    fireEvent.click(screen.getByText('Sign out'));
    expect(await screen.findByText('Sign in')).toBeVisible();
    expect(screen.queryByText('Updated note')).toBeNull();
  } finally {
    vi.unstubAllGlobals();
  }
});
test('R01 unauthenticated routes remain closed after failed login', async () => {
  const signInWithPassword = vi
    .fn()
    .mockResolvedValue({ error: { message: 'provider details' } });
  const unsubscribe = vi.fn();
  const client = {
    auth: {
      signInWithPassword,
      onAuthStateChange: (callback: (event: string, session: null) => void) => {
        callback('INITIAL_SESSION', null);
        return { data: { subscription: { unsubscribe } } };
      },
    },
  } as unknown as SupabaseClient;
  const { unmount } = render(<Auth client={client} />);
  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: 'sample@example.invalid' },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'synthetic' },
  });
  fireEvent.click(screen.getByText('Sign in'));
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Could not sign in',
  );
  expect(screen.queryByText('Planner')).toBeNull();
  unmount();
  expect(unsubscribe).toHaveBeenCalled();
});
