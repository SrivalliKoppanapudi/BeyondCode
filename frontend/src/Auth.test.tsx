import { render, screen, fireEvent } from '@testing-library/react';
import { test, vi, expect } from 'vitest';
import { Auth } from './Auth';
import type { SupabaseClient } from '@supabase/supabase-js';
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
