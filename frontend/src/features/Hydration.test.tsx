import { useState } from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect } from 'vitest';
import { Routines } from './Hydration';
function Harness() {
  const [logs, setLogs] = useState<number[]>([]);
  return <Routines logs={logs} setLogs={setLogs} target={250} serving={250} />;
}
describe('R04/R05 routines', () => {
  it('logs an explicit serving, reaches target, undoes, toggles habits and snoozes', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    expect(screen.getByRole('button', { name: 'Undo' })).toBeDisabled();
    await user.click(screen.getByRole('button', { name: 'Log 250 ml' }));
    expect(
      screen.getByText('Your demo target is reached. No more prompts today.'),
    ).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Undo' }));
    expect(screen.getByText('250 ml to your demo target')).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Logged' }));
    await user.click(
      screen.getAllByRole('button', { name: 'Mark done' })[0] as HTMLElement,
    );
    await user.click(screen.getByRole('button', { name: 'Snooze 15 min' }));
    expect(screen.getByRole('status')).toHaveTextContent('Snoozed · 18:15');
    await user.click(screen.getByRole('button', { name: 'Dismiss' }));
    expect(screen.getByRole('status')).toHaveTextContent('Dismissed for today');
  });
});
