import { render, screen, within, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { Planner } from './Planner';
import { initialPlan, revisedPlan } from '@/lib/mock-data';
describe('R07/F06 planner', () => {
  it('requires explicit confirmation and protects fixed commitments', async () => {
    const user = userEvent.setup();
    const apply = vi.fn();
    render(<Planner plan={initialPlan} onApply={apply} announce={vi.fn()} />);
    expect(screen.getByText('Before')).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Approve revision' }));
    expect(apply).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    await waitFor(() =>
      expect(
        screen.getByRole('button', { name: 'Approve revision' }),
      ).toHaveFocus(),
    );
    expect(apply).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: 'Approve revision' }));
    await user.click(
      within(screen.getByRole('dialog')).getByRole('button', {
        name: 'Confirm revision',
      }),
    );
    expect(apply).toHaveBeenCalledWith(revisedPlan);
    expect(screen.getByText('Your demo evening is updated.')).toBeVisible();
  });
  it('blocks stale and conflicting approval and recovers from failure', async () => {
    const user = userEvent.setup();
    render(<Planner plan={initialPlan} onApply={vi.fn()} announce={vi.fn()} />);
    const states = screen.getByLabelText('Preview a state');
    await user.selectOptions(states, 'stale');
    expect(
      screen.getByRole('button', { name: 'Approve revision' }),
    ).toBeDisabled();
    expect(screen.getByRole('alert')).toHaveTextContent('Your plan changed');
    await user.selectOptions(states, 'conflict');
    expect(screen.getByRole('alert')).toHaveTextContent('fixed dinner');
    await user.selectOptions(states, 'error');
    await user.click(screen.getByRole('button', { name: 'Retry' }));
    expect(
      screen.getByRole('button', { name: 'Approve revision' }),
    ).toBeEnabled();
    await user.click(screen.getByRole('button', { name: 'Keep original' }));
    expect(
      screen.getByText('Proposal rejected. Your plan is unchanged.'),
    ).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Review again' }));
    await user.clear(screen.getByLabelText('What changed in your day?'));
    expect(
      screen.getByRole('button', { name: 'Preview demo revision' }),
    ).toBeDisabled();
    await user.type(
      screen.getByLabelText('What changed in your day?'),
      'Release at 7',
    );
    await user.click(
      screen.getByRole('button', { name: 'Preview demo revision' }),
    );
  });
});
