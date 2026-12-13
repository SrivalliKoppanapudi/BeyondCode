import { useState } from 'react';
import { ArrowRight, Check, Sparkles, ShieldCheck, Leaf } from 'lucide-react';
import { Button } from '@/components/ui/button';
export function Login({ onComplete }: { onComplete: (name: string) => void }) {
  const [step, setStep] = useState(0);
  const [name, setName] = useState('Alex');
  const [timezone, setTimezone] = useState('Asia/Kolkata');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  return (
    <main className="login-layout">
      <section className="login-story">
        <div className="brand">
          <span className="brand-symbol">
            <Sparkles size={23} />
          </span>
          Beyond<span className="font-normal">Code</span>
          <span className="brand-period">.</span>
        </div>
        <div>
          <p className="eyebrow">AMBITIOUS AT WORK. PRESENT IN LIFE.</p>
          <h1>
            Make room
            <br />
            for what
            <br />
            <span>matters.</span>
          </h1>
          <p className="text-secondary mt-6 max-w-sm">
            Your work, your growth, your everyday rituals. A little more in
            balance.
          </p>
          <div className="login-preview">
            <span className="feature-icon small">
              <Leaf size={19} />
            </span>
            <div>
              <strong>A day that adapts to you</strong>
              <p className="text-sm text-secondary">
                Thoughtful plans. Protected personal time.
              </p>
            </div>
            <Check size={18} className="text-primary" />
          </div>
        </div>
        <p className="text-sm text-secondary">
          Build your career. Live your life.
        </p>
      </section>
      <section className="login-form">
        <div className="w-full max-w-md">
          <span className="eyebrow">
            {step === 0 ? 'YOUR NEXT CHAPTER' : 'LET’S FIND YOUR RHYTHM'}
          </span>
          <h2 className="text-3xl mt-3">
            {step === 0
              ? 'Welcome to BeyondCode.'
              : 'A day that feels like yours.'}
          </h2>
          <p className="text-secondary mt-3 mb-8">
            {step === 0
              ? 'Explore an interactive frontend demo. No account, password, or real sign-in required.'
              : 'These sample preferences are yours to review. You can change them later.'}
          </p>
          <form
            className="form-stack"
            onSubmit={(e) => {
              e.preventDefault();
              if (step === 0) {
                setLoading(true);
                setTimeout(() => {
                  setLoading(false);
                  setStep(1);
                }, 250);
              } else onComplete(name);
            }}
          >
            {step === 0 ? (
              <>
                <label>
                  Your first name
                  <input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    maxLength={60}
                    required
                    autoComplete="given-name"
                  />
                </label>
                <Button type="submit" disabled={loading}>
                  {loading ? 'Opening demo…' : 'Explore the demo'}
                  <ArrowRight size={17} />
                </Button>
                <Button
                  variant="ghost"
                  type="button"
                  onClick={() => setError(!error)}
                >
                  Preview sign-in error
                </Button>
                {error && (
                  <p role="alert" className="notice warning">
                    Sample sign-in failed. No authentication service is
                    connected. Use Explore the demo to continue.
                  </p>
                )}
              </>
            ) : (
              <>
                <div className="flex gap-2 mb-2">
                  <BadgeStep number="1" text="Preferences" />
                  <BadgeStep number="2" text="Your demo" />
                </div>
                <label>
                  Timezone
                  <select
                    value={timezone}
                    onChange={(e) => setTimezone(e.target.value)}
                  >
                    <option>Asia/Kolkata</option>
                    <option>Europe/London</option>
                    <option>America/New_York</option>
                  </select>
                </label>
                <div className="form-grid">
                  <label>
                    Work starts
                    <input type="time" defaultValue="09:00" required />
                  </label>
                  <label>
                    Work ends
                    <input type="time" defaultValue="17:30" required />
                  </label>
                  <label>
                    Bedtime
                    <input type="time" defaultValue="23:00" required />
                  </label>
                  <label>
                    Interests
                    <input defaultValue="Walking, reading" />
                  </label>
                </div>
                <p className="text-xs text-secondary">
                  The seeded schedule uses Asia/Kolkata regardless of this
                  onboarding preview. No reminders are created.
                </p>
                <fieldset>
                  <legend className="font-medium text-sm mb-3">
                    Optional choices · preview only
                  </legend>
                  {[
                    'External AI processing',
                    'Local journal indexing',
                    'AI memory retrieval',
                  ].map((label) => (
                    <label className="checkbox-label" key={label}>
                      <input type="checkbox" />
                      {label}
                    </label>
                  ))}
                </fieldset>
                <Button type="submit">
                  Start my demo day <ArrowRight size={17} />
                </Button>
                <Button
                  variant="ghost"
                  type="button"
                  onClick={() => setStep(0)}
                >
                  Back
                </Button>
              </>
            )}
          </form>
          <div className="subtle-note">
            <ShieldCheck size={18} />
            <span>
              Sample data only. Nothing leaves your browser. Changes reset on
              refresh.
            </span>
          </div>
        </div>
      </section>
    </main>
  );
}
function BadgeStep({ number, text }: { number: string; text: string }) {
  return (
    <span className="badge badge-blue">
      {number} · {text}
    </span>
  );
}
