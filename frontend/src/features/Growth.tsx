import { useState } from 'react';
import {
  ArrowUpRight,
  Check,
  Flag,
  Mountain,
  BookOpen,
  ArrowRight,
} from 'lucide-react';
import { Card, Heading, Badge, SectionTitle } from '@/components/shared';
import { Button } from '@/components/ui/button';
import { milestones, resources, milestoneCount } from '@/lib/mock-data';
import { goalProgress } from '@/lib/model';
export function Growth({
  goal,
  setGoal,
  completed,
  setCompleted,
}: {
  goal: string;
  setGoal: (value: string) => void;
  completed: string[];
  setCompleted: (value: string[]) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(goal);
  const [active, setActive] = useState(1);
  const progress = goalProgress(completed.length, milestoneCount);
  return (
    <>
      <Heading
        eyebrow="THE BIGGER PICTURE"
        title="Build the career you imagine."
        description="One meaningful goal. Small, intentional steps. Room for the rest of life."
        action={<Badge tone="blue">Growth · P1 prototype</Badge>}
      />
      <Card className="growth-hero">
        <div>
          <Badge tone="blue">
            <Flag size={13} /> YOUR ACTIVE GOAL
          </Badge>
          <h2 className="mt-5 text-2xl">{goal}</h2>
          <p className="text-secondary mt-3">
            12-week learning roadmap · 3 hours / week · Sample plan
          </p>
          <div className="flex gap-3 mt-6">
            <Button
              variant="outline"
              onClick={() => {
                setDraft(goal);
                setEditing(!editing);
              }}
            >
              Edit goal
            </Button>
            <span className="text-sm text-secondary self-center">
              Your daily schedule stays unchanged.
            </span>
          </div>
          {editing && (
            <form
              className="flex gap-2 mt-4 flex-wrap"
              onSubmit={(e) => {
                e.preventDefault();
                if (draft.trim()) {
                  setGoal(draft.trim());
                  setEditing(false);
                }
              }}
            >
              <label className="sr-only" htmlFor="career-goal">
                Career goal
              </label>
              <input
                id="career-goal"
                required
                maxLength={200}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
              />
              <Button type="submit">Save goal locally</Button>
            </form>
          )}
        </div>
        <div
          className="goal-ring"
          style={{
            background: `conic-gradient(var(--primary) ${progress}%, var(--muted) 0)`,
          }}
        >
          <div>
            <strong>{progress}%</strong>
            <span>of your roadmap</span>
          </div>
        </div>
      </Card>
      <div className="section-title mt-8">
        <h2>Your learning roadmap</h2>
        <span className="text-sm text-secondary">
          {completed.length} of {milestoneCount} milestones complete
        </span>
      </div>
      <div className="roadmap">
        {milestones.map((milestone, index) => (
          <button
            key={milestone.title}
            className={`roadmap-step ${active === index ? 'selected' : ''}`}
            onClick={() => setActive(index)}
            aria-pressed={active === index}
          >
            <span className="step-number">
              {index === 0 ? (
                <Check size={18} />
              ) : (
                String(index + 1).padStart(2, '0')
              )}
            </span>
            <p className="eyebrow">PHASE {index + 1}</p>
            <h3>{milestone.title}</h3>
            <p className="text-sm text-secondary mt-2">{milestone.detail}</p>
            <span className="text-primary text-sm mt-4 flex items-center gap-2">
              View milestones <ArrowRight size={14} />
            </span>
          </button>
        ))}
      </div>
      <div className="two-columns mt-6">
        <Card>
          <SectionTitle
            title={milestones[active]?.title ?? 'Milestones'}
            detail="Check off a milestone as you finish. Demo progress only."
          />
          {milestones[active]?.items.map((item) => (
            <label className="list-row cursor-pointer" key={item}>
              <input
                type="checkbox"
                checked={completed.includes(item)}
                onChange={() =>
                  setCompleted(
                    completed.includes(item)
                      ? completed.filter((value) => value !== item)
                      : [...completed, item],
                  )
                }
              />
              <span>{item}</span>
            </label>
          ))}
        </Card>
        <Card>
          <SectionTitle
            title="Learn something useful"
            detail="Free, public reading for your next step."
          />
          <div className="flex gap-3 mt-5">
            <div className="feature-icon">
              <BookOpen size={23} />
            </div>
            <div>
              <h3>{resources[0]?.title}</h3>
              <p className="text-sm text-secondary my-2">
                {resources[0]?.description}
              </p>
              <a
                className="resource-link"
                href="https://github.com/donnemartin/system-design-primer"
                target="_blank"
                rel="noreferrer"
              >
                Open on GitHub <ArrowUpRight size={15} />
                <span className="sr-only"> (opens in new tab)</span>
              </a>
            </div>
          </div>
          <div className="subtle-note">
            <Mountain size={17} /> A roadmap is a guide. Adjust it as you grow.
          </div>
        </Card>
      </div>
    </>
  );
}
