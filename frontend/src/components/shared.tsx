import type { ReactNode } from 'react';
import { ArrowUpRight, LockKeyhole, Check, Sparkles } from 'lucide-react';
import type { PlanItem } from '@/lib/mock-data';
import { Button } from './ui/button';
export function Card({
  children,
  className = '',
}: {
  children: ReactNode;
  className?: string;
}) {
  return <section className={`card ${className}`}>{children}</section>;
}
export function Badge({
  children,
  tone = 'neutral',
}: {
  children: ReactNode;
  tone?: 'neutral' | 'blue' | 'green' | 'amber';
}) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
export function Heading({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="text-secondary mt-2">{description}</p>
      </div>
      {action}
    </div>
  );
}
export function SectionTitle({
  title,
  detail,
  action,
}: {
  title: string;
  detail?: string;
  action?: ReactNode;
}) {
  return (
    <div className="section-title">
      <div>
        <h2>{title}</h2>
        {detail && <p className="text-sm text-secondary mt-1">{detail}</p>}
      </div>
      {action}
    </div>
  );
}
export function Timeline({
  items,
  compact = false,
}: {
  items: PlanItem[];
  compact?: boolean;
}) {
  return (
    <ol className={compact ? 'timeline compact' : 'timeline'}>
      {items.map((item) => (
        <li
          key={item.id}
          className={`timeline-row ${item.completed ? 'completed' : ''}`}
        >
          <span className="timeline-time">{item.time}</span>
          <span className={`timeline-dot ${item.category}`}>
            {item.completed && <Check size={10} />}
          </span>
          <div className={`timeline-item ${item.category}`}>
            <div className="flex justify-between gap-2">
              <strong>{item.title}</strong>
              {item.fixed && (
                <LockKeyhole aria-label="Fixed commitment" size={14} />
              )}
            </div>
            <p className="text-xs text-secondary mt-1">
              {item.time} – {item.end} ·{' '}
              {item.completed
                ? 'Completed'
                : item.fixed
                  ? 'Fixed commitment'
                  : 'Flexible'}
            </p>
            {item.reason && <p className="change-reason">↳ {item.reason}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}
export function Empty({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="empty-state">
      <Sparkles size={24} />
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}
export function TextLink({
  children,
  onClick,
}: {
  children: ReactNode;
  onClick: () => void;
}) {
  return (
    <Button variant="ghost" onClick={onClick} className="text-primary px-1">
      {children}
      <ArrowUpRight size={15} />
    </Button>
  );
}
