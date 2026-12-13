import { useState } from 'react';
import {
  BookOpen,
  Droplets,
  Leaf,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { Card, Heading, Badge, SectionTitle } from '@/components/shared';
import { Button } from '@/components/ui/button';
import { week } from '@/lib/mock-data';
export function Review() {
  const [previous, setPrevious] = useState(false);
  return (
    <>
      <Heading
        eyebrow="PAUSE. NOTICE. CONTINUE."
        title="A week of small steps."
        description="A gentle look at what you logged, and what you want to carry forward."
        action={<Badge>P1 prototype</Badge>}
      />
      <div className="week-selector">
        <Button
          variant="ghost"
          size="icon"
          aria-label="Previous week"
          onClick={() => setPrevious(true)}
          disabled={previous}
        >
          <ChevronLeft size={18} />
        </Button>
        <strong>
          {previous ? 'November 30 – December 6' : 'December 7 – 13, 2026'}
        </strong>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Current week"
          onClick={() => setPrevious(false)}
          disabled={!previous}
        >
          <ChevronRight size={18} />
        </Button>
      </div>
      {previous ? (
        <Card>
          <h2>No sample logs for this week.</h2>
          <p className="text-secondary mt-3">
            Missing logs are unknown, not missed habits. Return to the current
            week to explore sample data.
          </p>
        </Card>
      ) : (
        <>
          <div className="stat-grid three">
            <Card>
              <BookOpen className="text-primary" size={20} />
              <p className="stat-number">6</p>
              <p className="text-secondary text-sm">Work notes captured</p>
            </Card>
            <Card>
              <Droplets className="text-primary" size={20} />
              <p className="stat-number">
                5,000 <span>ml</span>
              </p>
              <p className="text-secondary text-sm">Water explicitly logged</p>
            </Card>
            <Card>
              <Leaf className="text-primary" size={20} />
              <p className="stat-number">8</p>
              <p className="text-secondary text-sm">Habit completions logged</p>
            </Card>
          </div>
          <div className="two-columns mt-6">
            <Card>
              <SectionTitle
                title="A little care, day by day"
                detail="Hydration logs · Sample data · Future days are unknown"
              />
              <div
                className="bar-chart"
                role="img"
                aria-label="Water logged: Monday 1750 ml, Tuesday 2000 ml, Wednesday 1250 ml. Thursday through Sunday unknown."
              >
                {week.map((day) => (
                  <div className="bar-column" key={day.day}>
                    <span className="bar-value">
                      {day.water === null ? '—' : `${day.water / 1000} L`}
                    </span>
                    <div className="bar-track">
                      <span
                        className={day.water === null ? 'unknown-bar' : ''}
                        style={{
                          height:
                            day.water === null
                              ? '4px'
                              : `${(day.water / 2000) * 100}%`,
                        }}
                      />
                    </div>
                    <span className="text-xs text-secondary">{day.day}</span>
                  </div>
                ))}
              </div>
            </Card>
            <Card className="soft-card">
              <Badge tone="green">A MOMENT TO REFLECT</Badge>
              <h2 className="mt-5">You’re making space for both.</h2>
              <p className="text-secondary mt-4">
                Your sample journal captures engineering progress and time spent
                learning. Your routines tell another part of the story.
              </p>
              <p className="text-secondary mt-4">
                There’s no score here. What felt useful? What would you like to
                make easier next week?
              </p>
              <label className="block mt-5 text-sm font-medium">
                A thought for next week
                <textarea
                  className="w-full mt-2"
                  rows={3}
                  placeholder="I’d like to make more room for…"
                />
              </label>
              <p className="text-xs text-secondary mt-2">
                Reflection is a temporary draft; it is not saved.
              </p>
            </Card>
          </div>
        </>
      )}
    </>
  );
}
