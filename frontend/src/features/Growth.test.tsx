import { useState } from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect } from 'vitest';
import { Growth } from './Growth';
import { Review } from './Review';
function GrowthFixture() {
  const [goal, setGoal] = useState('Become a confident system designer');
  const [completed, setCompleted] = useState([
    'HTTP & networking',
    'Database indexing',
    'Concurrency fundamentals',
  ]);
  return (
    <Growth
      goal={goal}
      setGoal={setGoal}
      completed={completed}
      setCompleted={setCompleted}
    />
  );
}
describe('R09/R10 prototype backlog screens', () => {
  it('updates a goal and tracks milestones without altering a schedule', async () => {
    const user = userEvent.setup();
    render(<GrowthFixture />);
    await user.click(screen.getByRole('button', { name: 'Edit goal' }));
    await user.clear(screen.getByLabelText('Career goal'));
    await user.type(
      screen.getByLabelText('Career goal'),
      'Build architecture confidence',
    );
    await user.click(screen.getByRole('button', { name: 'Save goal locally' }));
    expect(screen.getByText('Build architecture confidence')).toBeVisible();
    await user.click(screen.getByLabelText('Caching patterns'));
    expect(screen.getByText('44%')).toBeVisible();
    await user.click(screen.getByLabelText('Caching patterns'));
    await user.click(
      screen.getByRole('button', { name: /Strengthen the foundations/ }),
    );
    await user.click(screen.getByLabelText('HTTP & networking'));
    expect(screen.getByText('22%')).toBeVisible();
  });
  it('treats missing review logs as unknown', async () => {
    const user = userEvent.setup();
    render(<Review />);
    expect(screen.getByRole('img')).toHaveAccessibleName(
      /Thursday through Sunday unknown/,
    );
    await user.click(screen.getByRole('button', { name: 'Previous week' }));
    expect(screen.getByText('No sample logs for this week.')).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Current week' }));
    expect(screen.getByRole('img')).toBeVisible();
  });
});
