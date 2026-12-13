import { useState } from 'react';
import {
  ArrowRight,
  Check,
  LockKeyhole,
  Sparkles,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { Card, Heading, Badge, Timeline } from '@/components/shared';
import { Button } from '@/components/ui/button';
import { ConfirmDialog } from '@/components/ui/dialog';
import { initialPlan, revisedPlan, type PlanItem } from '@/lib/mock-data';
import { decideProposal, type ProposalState } from '@/lib/model';
export function Planner({
  plan,
  onApply,
  announce,
}: {
  plan: PlanItem[];
  onApply: (items: PlanItem[]) => void;
  announce: (message: string) => void;
}) {
  const [state, setState] = useState<ProposalState>('ready');
  const [decision, setDecision] = useState<'approved' | 'rejected' | null>(
    null,
  );
  const [confirm, setConfirm] = useState(false);
  const [request, setRequest] = useState(
    'I need to work until 7 PM for an urgent release.',
  );
  const reset = () => {
    setState('ready');
    setDecision(null);
    announce('A fresh demo proposal is ready for review.');
  };
  return (
    <>
      <Heading
        eyebrow="YOUR DAY, WITH ROOM TO ADAPT"
        title="Plans change. Your balance stays."
        description="Make space for the unexpected, without giving up what matters."
        action={
          <Badge tone="blue">
            <Sparkles size={13} /> Adaptive planner
          </Badge>
        }
      />
      <Card className="planner-request">
        <div className="feature-icon">
          <Sparkles size={22} />
        </div>
        <div className="grow">
          <label htmlFor="plan-change" className="font-semibold">
            What changed in your day?
          </label>
          <div className="flex gap-3 mt-3 flex-wrap">
            <input
              id="plan-change"
              className="grow"
              value={request}
              maxLength={500}
              onChange={(e) => setRequest(e.target.value)}
            />
            <Button disabled={!request.trim()} onClick={reset}>
              Preview demo revision <ArrowRight size={16} />
            </Button>
          </div>
          <p className="text-xs text-secondary mt-2">
            Fixture scenario: urgent work until 19:00 · Asia/Kolkata. Custom
            text is not interpreted.
          </p>
        </div>
      </Card>
      <div className="planner-assurance">
        <span>
          <ShieldCheck size={16} /> Your approval comes first
        </span>
        <span>
          <LockKeyhole size={16} /> Fixed commitments protected
        </span>
        <span>
          <Check size={16} /> Bedtime stays at 23:00
        </span>
      </div>
      {decision ? (
        <div role="status" className="notice success">
          <Check size={20} />
          <div>
            <strong>
              {decision === 'approved'
                ? 'Your demo evening is updated.'
                : 'Proposal rejected. Your plan is unchanged.'}
            </strong>
            <p>
              {decision === 'approved'
                ? 'Only this in-memory demo changed. No reminders were sent.'
                : 'You can review another proposal whenever you like.'}
            </p>
          </div>
          <Button variant="outline" onClick={reset}>
            Review again
          </Button>
        </div>
      ) : null}
      <div className="comparison">
        <Card>
          <div className="comparison-heading">
            <div>
              <p className="eyebrow">THE ORIGINAL</p>
              <h2>Before</h2>
            </div>
            <Badge>Plan v1</Badge>
          </div>
          <Timeline items={initialPlan} compact />
        </Card>
        <Card className="proposed">
          <div className="comparison-heading">
            <div>
              <p className="eyebrow">A LITTLE MORE FLEXIBLE</p>
              <h2>
                Proposed evening{' '}
                <Sparkles size={18} className="inline text-primary" />
              </h2>
            </div>
            <Badge tone="blue">
              {decision === 'approved' ? 'Applied locally' : 'For your review'}
            </Badge>
          </div>
          <Timeline items={revisedPlan} compact />
        </Card>
      </div>
      <Card className="mt-6">
        <div className="flex items-start gap-3">
          <div className="feature-icon small">
            <Check size={18} />
          </div>
          <div>
            <h3>A thoughtful adjustment, not a full reset</h3>
            <p className="text-secondary text-sm mt-1">
              Work gets 90 more minutes. Dinner and wind-down stay fixed. Your
              walk and study session keep their full durations.
            </p>
          </div>
        </div>
        <div className="demo-controls">
          <label htmlFor="proposal-state">Preview a state</label>
          <select
            id="proposal-state"
            value={state}
            onChange={(e) => {
              const value = e.target.value;
              if (
                value === 'ready' ||
                value === 'stale' ||
                value === 'conflict' ||
                value === 'error'
              )
                setState(value);
              setDecision(null);
            }}
          >
            <option value="ready">Ready for review</option>
            <option value="stale">Plan changed</option>
            <option value="conflict">Unresolved conflict</option>
            <option value="error">Save failure</option>
          </select>
        </div>
        {state !== 'ready' && (
          <div role="alert" className="notice warning">
            {state === 'stale'
              ? 'Your plan changed. Review a fresh proposal.'
              : state === 'conflict'
                ? 'The release overlaps your fixed dinner. Choose what can move before approval.'
                : 'The simulated save failed. Your original plan is safe; retry when ready.'}
            <Button variant="outline" onClick={reset}>
              <RefreshCw size={14} />{' '}
              {state === 'error' ? 'Retry' : 'Refresh proposal'}
            </Button>
          </div>
        )}
        <div className="approval-bar">
          <p className="text-sm text-secondary">
            {decision
              ? 'Decision recorded for this session.'
              : 'Nothing changes until you approve.'}
          </p>
          <div className="flex gap-3">
            <Button
              variant="outline"
              disabled={decision !== null}
              onClick={() => {
                onApply(decideProposal(plan, revisedPlan, 'reject', state));
                setDecision('rejected');
              }}
            >
              Keep original
            </Button>
            <Button
              disabled={state !== 'ready' || decision !== null}
              onClick={() => setConfirm(true)}
            >
              Approve revision <Check size={16} />
            </Button>
          </div>
        </div>
      </Card>
      <ConfirmDialog
        open={confirm}
        onOpenChange={setConfirm}
        title="Apply this demo revision?"
        description="Extend work to 19:00, move the full walk to 20:00–20:45, and study to 20:45–21:45. Dinner and wind-down stay unchanged. This affects local mock data only."
      >
        <div className="flex justify-end gap-3">
          <Button
            variant="outline"
            data-dialog-initial-focus
            onClick={() => setConfirm(false)}
          >
            Cancel
          </Button>
          <Button
            onClick={() => {
              onApply(decideProposal(plan, revisedPlan, 'approve', state));
              setDecision('approved');
              setConfirm(false);
              announce(
                'Demo plan approved. Today now shows the revised schedule.',
              );
            }}
          >
            Confirm revision
          </Button>
        </div>
      </ConfirmDialog>
    </>
  );
}
