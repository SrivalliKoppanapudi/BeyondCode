import { useState } from 'react';
import { Connected } from './Connected';
import { Button } from './components/ui/button';
export function Sandbox() {
  const [token, signIn] = useState('');
  const [error, fail] = useState(false);
  return (
    <>
      <div className="bg-slate-900 p-3 text-center text-sm text-white">
        Local sandbox · Shared synthetic account · No delivery · Use sample data
        only
      </div>
      {token ? (
        <Connected token={token} logout={() => signIn('')} />
      ) : (
        <main className="card mx-auto mt-12 grid max-w-md gap-4">
          <h1>BeyondCode</h1>
          <p>Build your career. Live your life.</p>
          <p>
            Explore a temporary database. Reload to renew the five-minute demo
            session.
          </p>
          <Button
            onClick={async () => {
              try {
                const r = await fetch('/sandbox/session', {
                  cache: 'no-store',
                });
                if (!r.ok) throw Error();
                signIn((await r.json()).token);
              } catch {
                fail(true);
              }
            }}
          >
            Open sandbox
          </Button>
          {error && <p role="alert">Start the local demo server and retry.</p>}
        </main>
      )}
    </>
  );
}
