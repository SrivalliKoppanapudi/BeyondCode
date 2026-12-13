import { useState } from 'react';
import {
  ArrowRight,
  Sparkles,
  CalendarDays,
  Check,
  BookOpen,
  Sunset,
  Bell,
  Leaf,
  Coffee,
  X,
} from 'lucide-react';
import {
  Card,
  Heading,
  Badge,
  SectionTitle,
  Timeline,
  TextLink,
} from '@/components/shared';
import { Button } from '@/components/ui/button';
import { Hydration } from './Hydration';
import {
  milestoneCount,
  type Page,
  type PlanItem,
  type Note,
} from '@/lib/mock-data';
export function Today({
  name,
  plan,
  notes,
  logs,
  setLogs,
  navigate,
  personal,
  onPersonal,
  target,
  serving,
  onAssistant,
  goal,
  completed,
}: {
  name: string;
  plan: PlanItem[];
  notes: Note[];
  logs: number[];
  setLogs: (logs: number[]) => void;
  navigate: (page: Page) => void;
  personal: boolean;
  onPersonal: () => void;
  target: number;
  serving: number;
  onAssistant: (text: string) => void;
  goal: string;
  completed: number;
}) {
  const [draft, setDraft] = useState('');
  return (
    <>
      <Heading
        eyebrow="A LITTLE INTENTION GOES A LONG WAY"
        title={personal ? `Time for you, ${name}.` : `Good afternoon, ${name}.`}
        description={
          personal
            ? 'Close the workday. Open a little space for yourself.'
            : 'You’ve made a good start. Let’s make room for the rest of your day.'
        }
        action={
          <Button variant="outline" onClick={onPersonal}>
            <Sunset size={17} />
            {personal ? 'Resume work' : 'Clock out'}
          </Button>
        }
      />
      {personal && <PersonalSuggestion />}
      <Card className="quick-assistant">
        <div>
          <h2>Ask your assistant</h2>
          <p className="text-sm text-secondary">
            Start a conversation in the local demo.
          </p>
        </div>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (draft.trim()) onAssistant(draft.trim());
          }}
        >
          <label className="sr-only" htmlFor="today-assistant">
            Ask your assistant
          </label>
          <input
            id="today-assistant"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="What would you like help with?"
            maxLength={2000}
          />
          <Button type="submit" disabled={!draft.trim()}>
            Continue <ArrowRight size={16} />
          </Button>
        </form>
      </Card>
      <div className="stat-grid">
        <Card>
          <div className="stat-label">
            <span>Your day</span>
            <CalendarDays size={17} />
          </div>
          <p className="stat-number">
            {plan.filter((item) => item.completed).length}
            <span> / {plan.length}</span>
          </p>
          <p className="text-sm text-secondary">Commitments complete</p>
        </Card>
        <Card>
          <div className="stat-label">
            <span>Daily rituals</span>
            <Check size={17} />
          </div>
          <p className="stat-number">
            2<span> / 3</span>
          </p>
          <p className="text-sm text-secondary">Small moments of care</p>
        </Card>
        <Card>
          <div className="stat-label">
            <span>Work journal</span>
            <BookOpen size={17} />
          </div>
          <p className="stat-number">
            {notes.length}
            <span> notes</span>
          </p>
          <p className="text-sm text-secondary">Progress worth remembering</p>
        </Card>
        <Card>
          <div className="stat-label">
            <span>Personal time</span>
            <Sunset size={17} />
          </div>
          <p className="stat-number">17:30</p>
          <p className="text-sm text-secondary">Your planned clock-out</p>
        </Card>
      </div>
      <section className="planner-hero">
        <div className="hero-art" aria-hidden="true">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="orbit orbit-three" />
          <div className="orbit-core">
            <Sparkles size={34} />
          </div>
          <span className="orbit-tag tag-work">Work</span>
          <span className="orbit-tag tag-life">Life</span>
          <span className="orbit-tag tag-growth">Growth</span>
        </div>
        <div className="hero-copy">
          <Badge tone="blue">
            <Sparkles size={13} /> YOUR DAY CAN ADAPT
          </Badge>
          <h2>
            Life happens.
            <br />
            Your plan can move with it.
          </h2>
          <p>
            Running late? Priorities shifted? Find a little more room in your
            day, while protecting the things that matter.
          </p>
          <Button onClick={() => navigate('planner')}>
            Rebalance my day <ArrowRight size={17} />
          </Button>
          <span className="hero-footnote">
            <Check size={13} /> You always have the final say.
          </span>
        </div>
      </section>
      <div className="dashboard-columns">
        <Card>
          <SectionTitle
            title="The shape of your day"
            detail="Wednesday, Dec 9 · Asia/Kolkata"
            action={<Badge>Demo schedule</Badge>}
          />
          <Timeline items={plan} />
          <div className="subtle-note">
            <Leaf size={16} /> Space for work. Space for you.
          </div>
        </Card>
        <div className="dashboard-side">
          <Card>
            <Hydration
              logs={logs}
              setLogs={setLogs}
              target={target}
              serving={serving}
            />
          </Card>
          <Card>
            <SectionTitle
              title="Career growth"
              detail="Sample learning roadmap"
            />
            <h3 className="mt-3">{goal}</h3>
            <p className="text-sm text-secondary mt-2">
              {completed} of {milestoneCount} milestones complete
            </p>
            <TextLink onClick={() => navigate('growth')}>
              View learning progress
            </TextLink>
          </Card>
          <Card className="reminder-card">
            <SectionTitle title="Coming up" action={<Bell size={18} />} />
            <p className="text-xs text-secondary mt-5">18:00 · PERSONAL</p>
            <h3 className="mt-2">A breath of fresh air</h3>
            <p className="text-sm text-secondary mt-2">
              Step away from the screen for your evening walk.
            </p>
            <TextLink onClick={() => navigate('routines')}>
              View routines
            </TextLink>
            <p className="text-xs text-secondary border-t pt-3 mt-2">
              In-app preview only. Delivery is not connected.
            </p>
          </Card>
          <Card>
            <SectionTitle title="A thought to keep" />
            <p className="text-sm text-secondary mt-4 line-clamp-3">
              {notes[0]?.body ??
                'No notes yet. Capture a small win or a lesson from today.'}
            </p>
            <TextLink onClick={() => navigate('journal')}>
              Open journal
            </TextLink>
          </Card>
        </div>
      </div>
      <div className="weekly-link">
        <div>
          <p className="eyebrow">A MOMENT OF PERSPECTIVE</p>
          <h3 className="mt-2">Small steps add up.</h3>
          <p className="text-sm text-secondary mt-1">
            Take a gentle look at your week so far.
          </p>
        </div>
        <Button variant="outline" onClick={() => navigate('review')}>
          Weekly review <ArrowRight size={16} />
        </Button>
      </div>
    </>
  );
}
export function PersonalSuggestion() {
  const [dismissed, setDismissed] = useState(false);
  const [accepted, setAccepted] = useState(false);
  return (
    <Card className="personal-banner">
      <div className="feature-icon">
        <Coffee size={24} />
      </div>
      <div className="grow">
        <p className="eyebrow">WORK CAN WAIT A LITTLE</p>
        <h2 className="mt-1">
          {dismissed
            ? 'Enjoy the space you’ve made.'
            : accepted
              ? 'A little reading sounds lovely.'
              : 'A cup of tea. A few good pages.'}
        </h2>
        <p className="text-secondary text-sm mt-2">
          {dismissed
            ? 'No activity needed. Your evening is yours.'
            : accepted
              ? 'Enjoy it at your own pace. Your schedule stays unchanged.'
              : 'An optional suggestion based on your sample interest in reading.'}
        </p>
        {!dismissed && !accepted && (
          <Button
            variant="outline"
            className="mt-4"
            onClick={() => setAccepted(true)}
          >
            That sounds nice <Check size={16} />
          </Button>
        )}
      </div>
      {!dismissed && (
        <Button
          variant="ghost"
          size="icon"
          aria-label="Dismiss activity suggestion"
          onClick={() => setDismissed(true)}
        >
          <X size={18} />
        </Button>
      )}
    </Card>
  );
}
