import { useEffect, useState } from 'react';
import type { Session, SupabaseClient } from '@supabase/supabase-js';
import { Connected } from './Connected';
import { Button } from './components/ui/button';

export function Auth({ client }: { client: SupabaseClient }) {
  const [session, set] = useState<Session | null>();
  const [busy, lock] = useState(false);
  const [message, say] = useState('');
  useEffect(() => {
    const { data } = client.auth.onAuthStateChange((_, current) =>
      set(current),
    );
    return () => data.subscription.unsubscribe();
  }, [client]);
  if (session === undefined)
    return <p role="status">Restoring your session…</p>;
  if (session)
    return (
      <>
        <Connected
          key={session.user.id}
          token={session.access_token}
          logout={async () => {
            const { error } = await client.auth.signOut({ scope: 'local' });
            say(error ? 'Could not sign out. Retry.' : '');
          }}
        />
        {message && <p role="alert">{message}</p>}
      </>
    );
  return (
    <main className="mx-auto max-w-md p-4 pt-16">
      <form
        className="card grid gap-5"
        onSubmit={async (e) => {
          e.preventDefault();
          if (busy) return;
          const f = new FormData(e.currentTarget);
          const create =
            (e.nativeEvent as SubmitEvent).submitter?.getAttribute('value') ===
            'create';
          const credentials = {
            email: String(f.get('email')).trim(),
            password: String(f.get('password')),
          };
          lock(true);
          say('');
          try {
            const { data, error } = create
              ? await client.auth.signUp(credentials)
              : await client.auth.signInWithPassword(credentials);
            if (error) throw Error();
            if (create && !data.session)
              say('Check your email to confirm registration, then sign in.');
          } catch {
            say(
              create
                ? 'Registration unavailable. Check the fields and retry.'
                : 'Could not sign in. Check your credentials and try again.',
            );
          } finally {
            lock(false);
          }
        }}
      >
        <h1>BeyondCode</h1>
        <p>Build your career. Live your life.</p>
        <label className="grid gap-1">
          Email
          <input name="email" autoComplete="email" type="email" required />
        </label>
        <label className="grid gap-1">
          Password
          <input
            name="password"
            autoComplete="current-password"
            type="password"
            required
          />
        </label>
        {message && <p role="alert">{message}</p>}
        <Button disabled={busy}>Sign in</Button>
        <Button value="create" disabled={busy} variant="outline">
          Create account
        </Button>
      </form>
    </main>
  );
}
