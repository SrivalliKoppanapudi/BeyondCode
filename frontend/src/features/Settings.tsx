import { useState } from 'react';
import type { Appearance } from '@/lib/appearance';
import { ShieldCheck, Bell, Brain, UserRound, Check } from 'lucide-react';
import { Card, Heading, SectionTitle, Badge } from '@/components/shared';
import { Button } from '@/components/ui/button';
import { ConfirmDialog } from '@/components/ui/dialog';
export function Settings({
  appearance = 'system',
  onAppearance = () => {},
  memories,
  setMemories,
  target,
  serving,
  onHydration,
  onSignOut,
  announce,
}: {
  appearance?: Appearance;
  onAppearance?: (value: Appearance) => void;
  memories: string[];
  setMemories: (items: string[]) => void;
  target: number;
  serving: number;
  onHydration: (target: number, serving: number) => void;
  onSignOut: () => void;
  announce: (message: string) => void;
}) {
  const [tab, setTab] = useState('Preferences');
  const [preview, setPreview] = useState(false);
  const [purge, setPurge] = useState(false);
  const [retrieval, setRetrieval] = useState(false);
  const [targetDraft, setTarget] = useState(target);
  const [servingDraft, setServing] = useState(serving);
  const [timezone, setTimezone] = useState('Asia/Kolkata');
  const [start, setStart] = useState('09:00');
  const [end, setEnd] = useState('17:30');
  const [bed, setBed] = useState('23:00');
  const [saved, setSaved] = useState(
    'Asia/Kolkata · 09:00–17:30 · Bedtime 23:00',
  );
  return (
    <>
      <Heading
        eyebrow="MAKE IT YOURS"
        title="Your preferences. Your boundaries."
        description="A few thoughtful settings to help BeyondCode fit into your life."
      />
      <div className="tabs" aria-label="Settings sections">
        {['Preferences', 'Appearance', 'Notifications', 'Privacy & memory'].map(
          (label) => (
            <Button
              key={label}
              variant={tab === label ? 'default' : 'ghost'}
              aria-pressed={tab === label}
              onClick={() => setTab(label)}
            >
              {label}
            </Button>
          ),
        )}
      </div>
      {tab === 'Appearance' && (
        <Card>
          <SectionTitle
            title="Appearance"
            detail="Choose a theme independently of your workspace mode. System follows your device."
          />
          <fieldset className="appearance-options">
            <legend>Color theme</legend>
            {(['light', 'dark', 'system'] as const).map((option) => (
              <label key={option}>
                <input
                  type="radio"
                  name="appearance"
                  value={option}
                  checked={appearance === option}
                  onChange={() => onAppearance(option)}
                />{' '}
                {option.charAt(0).toUpperCase() + option.slice(1)}
              </label>
            ))}
          </fieldset>
        </Card>
      )}
      {tab === 'Preferences' && (
        <>
          <Card>
            <SectionTitle
              title="Your everyday rhythm"
              detail="Schedule changes are previewed before they apply to this demo."
              action={<UserRound size={20} />}
            />
            <form
              className="form-grid mt-6"
              onSubmit={(e) => {
                e.preventDefault();
                setPreview(true);
              }}
            >
              <label>
                Display name
                <input defaultValue="Alex Morgan" maxLength={80} />
              </label>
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
              <label>
                Work starts
                <input
                  type="time"
                  value={start}
                  onChange={(e) => setStart(e.target.value)}
                  required
                />
              </label>
              <label>
                Work ends
                <input
                  type="time"
                  value={end}
                  onChange={(e) => setEnd(e.target.value)}
                  required
                />
              </label>
              <label>
                Bedtime
                <input
                  type="time"
                  value={bed}
                  onChange={(e) => setBed(e.target.value)}
                  required
                />
              </label>
              <label>
                Interests
                <input defaultValue="Reading, walking, music" maxLength={200} />
              </label>
              <label>
                Demo hydration target (ml)
                <input
                  type="number"
                  min="1"
                  max="10000"
                  required
                  value={targetDraft}
                  onChange={(e) => setTarget(Number(e.target.value))}
                />
              </label>
              <label>
                Demo serving size (ml)
                <input
                  type="number"
                  min="1"
                  max="2000"
                  required
                  value={servingDraft}
                  onChange={(e) => setServing(Number(e.target.value))}
                />
              </label>
              <div className="col-span-full">
                <Button type="submit">Preview changes</Button>
                <p className="text-xs text-secondary mt-3">
                  Current local preferences: {saved}
                </p>
              </div>
            </form>
          </Card>
          <Card className="mt-6">
            <h2>Demo session</h2>
            <p className="text-secondary mt-2 mb-4">
              Sign out clears all edits and returns to the sample login screen.
            </p>
            <Button variant="outline" onClick={onSignOut}>
              Sign out & reset demo
            </Button>
          </Card>
        </>
      )}
      {tab === 'Notifications' && (
        <Card>
          <SectionTitle
            title="A calmer kind of reminder"
            action={<Bell size={20} />}
          />
          <label className="list-row" htmlFor="optional-reminders">
            <input
              id="optional-reminders"
              aria-label="Optional reminders"
              type="checkbox"
              defaultChecked
            />
            <div>
              <h3>Optional reminders</h3>
              <p className="text-sm text-secondary">
                Preview preference only; no notifications are scheduled.
              </p>
            </div>
          </label>
          <label className="list-row" htmlFor="quiet-hours">
            <input id="quiet-hours" aria-label="Quiet hours" type="checkbox" />
            <div>
              <h3>Quiet hours · 23:00–07:00</h3>
              <p className="text-sm text-secondary">
                Review your own hours before enabling real reminders in a future
                version.
              </p>
            </div>
          </label>
          <div className="notice">
            <ShieldCheck size={20} />
            <div>
              <strong>Telegram is not connected</strong>
              <p>External linking and delivery are outside this prototype.</p>
            </div>
          </div>
        </Card>
      )}
      {tab === 'Privacy & memory' && (
        <>
          <Card>
            <SectionTitle
              title="Clear choices, separate controls"
              detail="All controls below are local previews. No data is sent or indexed."
              action={<ShieldCheck size={20} />}
            />
            {[
              'External AI processing',
              'Local journal indexing',
              'Optional telemetry export',
            ].map((label) => (
              <label className="list-row" key={label}>
                <input type="checkbox" />
                <span>{label}</span>
                <Badge>Demo only</Badge>
              </label>
            ))}
            <label className="list-row" htmlFor="memory-retrieval">
              <input
                id="memory-retrieval"
                aria-label="Memory retrieval"
                type="checkbox"
                checked={retrieval}
                onChange={(e) => setRetrieval(e.target.checked)}
              />
              <div>
                <h3>Memory retrieval</h3>
                <p className="text-sm text-secondary">
                  {retrieval
                    ? 'Enabled locally. Preferences still take priority.'
                    : 'Disabled. Saved preferences remain inspectable.'}
                </p>
              </div>
            </label>
          </Card>
          <Card className="mt-6">
            <SectionTitle
              title="Preferences you asked to remember"
              detail="Saved only for this session. No automatic memorization."
              action={<Brain size={20} />}
            />
            {memories.length ? (
              memories.map((memory, index) => (
                <div className="list-row" key={`${memory}-${index}`}>
                  <p className="grow">{memory}</p>
                  <Button
                    variant="ghost"
                    onClick={() =>
                      setMemories(memories.filter((_, i) => i !== index))
                    }
                    aria-label={`Forget ${memory}`}
                  >
                    Forget
                  </Button>
                </div>
              ))
            ) : (
              <p className="text-secondary py-6">
                No saved memories. You can preview one in Assistant.
              </p>
            )}
            <Button
              variant="outline"
              disabled={!memories.length}
              onClick={() => setPurge(true)}
            >
              Purge all local memories
            </Button>
          </Card>
        </>
      )}
      <ConfirmDialog
        open={preview}
        onOpenChange={setPreview}
        title="Review your preference changes"
        description={`Demo preferences: ${timezone}, work ${start}–${end}, bedtime ${bed}. Hydration ${targetDraft} ml, serving ${servingDraft} ml. No future reminders exist in this prototype; the timeline is a fixed fixture.`}
      >
        <div className="flex gap-3 justify-end">
          <Button
            variant="outline"
            data-dialog-initial-focus
            onClick={() => setPreview(false)}
          >
            Cancel
          </Button>
          <Button
            onClick={() => {
              onHydration(targetDraft, servingDraft);
              setSaved(`${timezone} · ${start}–${end} · Bedtime ${bed}`);
              setPreview(false);
              announce('Preferences saved for this demo session.');
            }}
          >
            <Check size={16} /> Confirm local preferences
          </Button>
        </div>
      </ConfirmDialog>
      <ConfirmDialog
        open={purge}
        onOpenChange={setPurge}
        title="Purge all local memories?"
        description="Remove every preference saved in this session and disable memory retrieval. Disabling retrieval alone keeps the records."
      >
        <div className="flex gap-3 justify-end">
          <Button
            variant="outline"
            data-dialog-initial-focus
            onClick={() => setPurge(false)}
          >
            Cancel
          </Button>
          <Button
            variant="destructive"
            onClick={() => {
              setMemories([]);
              setRetrieval(false);
              setPurge(false);
              announce('All local memories purged.');
            }}
          >
            Purge memories
          </Button>
        </div>
      </ConfirmDialog>
    </>
  );
}
