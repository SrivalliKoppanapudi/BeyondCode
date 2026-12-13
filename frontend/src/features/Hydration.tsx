import { useState } from 'react';
import {
  Droplets,
  Plus,
  Undo2,
  Check,
  Leaf,
  Footprints,
  BookOpen,
  Bell,
} from 'lucide-react';
import { Card, Heading, Badge, SectionTitle } from '@/components/shared';
import { Button } from '@/components/ui/button';
import { waterProgress } from '@/lib/model';
export function Hydration({
  logs,
  setLogs,
  target = 2000,
  serving = 250,
}: {
  logs: number[];
  setLogs: (logs: number[]) => void;
  target?: number;
  serving?: number;
}) {
  const progress = waterProgress(logs, target);
  return (
    <div>
      <div className="flex justify-between items-center">
        <div className="flex items-center gap-2">
          <Droplets size={19} className="text-primary" />
          <h3>Stay hydrated</h3>
        </div>
        <Badge tone="blue">{progress.percent}%</Badge>
      </div>
      <div className="water-total" aria-live="polite">
        <strong>{progress.total.toLocaleString()}</strong>
        <span> / {target.toLocaleString()} ml</span>
      </div>
      <div
        className="progress"
        role="progressbar"
        aria-label="Daily hydration"
        aria-valuenow={progress.total}
        aria-valuemin={0}
        aria-valuemax={Math.max(progress.total, target)}
      >
        <span style={{ width: `${progress.percent}%` }} />
      </div>
      <p className="text-sm text-secondary my-3">
        {progress.remaining
          ? `${progress.remaining.toLocaleString()} ml to your demo target`
          : 'Your demo target is reached. No more prompts today.'}
      </p>
      <div className="flex gap-2 flex-wrap">
        <Button variant="outline" onClick={() => setLogs([...logs, serving])}>
          <Plus size={16} /> Log {serving} ml
        </Button>
        <Button
          variant="ghost"
          disabled={!logs.length}
          onClick={() => setLogs(logs.slice(0, -1))}
        >
          <Undo2 size={15} /> Undo
        </Button>
      </div>
      <p className="text-xs text-secondary mt-3">
        Sample target & serving, adjustable in Settings.
      </p>
    </div>
  );
}
export function Routines({
  logs,
  setLogs,
  target,
  serving,
}: {
  logs: number[];
  setLogs: (logs: number[]) => void;
  target: number;
  serving: number;
}) {
  const [done, setDone] = useState<string[]>(['mindful']);
  const [reminder, setReminder] = useState('Upcoming · 18:00');
  return (
    <>
      <Heading
        eyebrow="SMALL THINGS, STEADILY"
        title="A little care goes a long way."
        description="Your routines, at your pace. Every log is a moment of attention."
      />
      <div className="two-columns">
        <Card>
          <Hydration
            logs={logs}
            setLogs={setLogs}
            target={target}
            serving={serving}
          />
        </Card>
        <Card className="soft-card">
          <Leaf size={28} className="text-primary mb-4" />
          <h2>Consistency, without pressure.</h2>
          <p className="text-secondary mt-3">
            Some days look different. Your routines are here to support you,
            with room to pause and begin again.
          </p>
          <Badge tone="green">{done.length} of 3 habits logged today</Badge>
        </Card>
      </div>
      <Card className="mt-6">
        <SectionTitle
          title="Daily rituals"
          detail="Demo reminders stay in the app. Nothing is delivered externally."
        />
        {[
          {
            id: 'mindful',
            title: 'A mindful start',
            detail: '5 minutes · Morning',
            icon: Leaf,
          },
          {
            id: 'walk',
            title: 'Get some fresh air',
            detail: '30 minutes · Evening',
            icon: Footprints,
          },
          {
            id: 'read',
            title: 'Read a few pages',
            detail: '15 minutes · Before bed',
            icon: BookOpen,
          },
        ].map((habit) => (
          <div className="list-row" key={habit.id}>
            <div className="feature-icon small">
              <habit.icon size={19} />
            </div>
            <div className="grow">
              <h3>{habit.title}</h3>
              <p className="text-sm text-secondary">{habit.detail}</p>
            </div>
            <Button
              aria-pressed={done.includes(habit.id)}
              variant={done.includes(habit.id) ? 'ghost' : 'outline'}
              onClick={() =>
                setDone(
                  done.includes(habit.id)
                    ? done.filter((id) => id !== habit.id)
                    : [...done, habit.id],
                )
              }
            >
              {done.includes(habit.id) ? (
                <>
                  <Check size={16} /> Logged
                </>
              ) : (
                'Mark done'
              )}
            </Button>
          </div>
        ))}
      </Card>
      <Card className="mt-6">
        <SectionTitle title="Next reminder" />
        <div className="list-row">
          <Bell size={20} />
          <div className="grow">
            <h3>Step away from the screen</h3>
            <p role="status" className="text-sm text-secondary">
              {reminder} · Asia/Kolkata · Local simulation
            </p>
          </div>
          <Button
            variant="outline"
            onClick={() => setReminder('Snoozed · 18:15')}
          >
            Snooze 15 min
          </Button>
          <Button
            variant="ghost"
            onClick={() => setReminder('Dismissed for today')}
          >
            Dismiss
          </Button>
        </div>
      </Card>
    </>
  );
}
