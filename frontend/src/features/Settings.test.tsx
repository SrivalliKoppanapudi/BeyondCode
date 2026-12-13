import { useState } from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { Settings } from './Settings';
function Harness({
  save = vi.fn(),
  signout = vi.fn(),
}: {
  save?: (target: number, serving: number) => void;
  signout?: () => void;
}) {
  const [memories, setMemories] = useState([
    'Short evening sessions',
    'Walk after work',
  ]);
  return (
    <Settings
      memories={memories}
      setMemories={setMemories}
      target={2000}
      serving={250}
      onHydration={save}
      onSignOut={signout}
      announce={vi.fn()}
    />
  );
}
describe('R01/R13 settings', () => {
  it('previews settings before applying and allows cancellation', async () => {
    const user = userEvent.setup();
    const save = vi.fn();
    const signout = vi.fn();
    render(<Harness save={save} signout={signout} />);
    await user.selectOptions(
      screen.getByLabelText('Timezone'),
      'Europe/London',
    );
    await user.clear(screen.getByLabelText('Work starts'));
    await user.type(screen.getByLabelText('Work starts'), '10:00');
    await user.clear(screen.getByLabelText('Work ends'));
    await user.type(screen.getByLabelText('Work ends'), '18:00');
    await user.clear(screen.getByLabelText('Bedtime'));
    await user.type(screen.getByLabelText('Bedtime'), '22:00');
    await user.clear(screen.getByLabelText('Demo hydration target (ml)'));
    await user.type(
      screen.getByLabelText('Demo hydration target (ml)'),
      '1500',
    );
    await user.clear(screen.getByLabelText('Demo serving size (ml)'));
    await user.type(screen.getByLabelText('Demo serving size (ml)'), '200');
    await user.click(screen.getByRole('button', { name: 'Preview changes' }));
    expect(save).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Cancel' })).toHaveFocus();
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    await user.click(screen.getByRole('button', { name: 'Preview changes' }));
    await user.click(
      screen.getByRole('button', { name: 'Confirm local preferences' }),
    );
    expect(save).toHaveBeenCalledWith(1500, 200);
    await user.click(screen.getByRole('button', { name: 'Notifications' }));
    expect(screen.getByText('Telegram is not connected')).toBeVisible();
    await user.click(screen.getByLabelText('Optional reminders'));
    await user.click(screen.getByLabelText('Quiet hours'));
    await user.click(screen.getByRole('button', { name: 'Preferences' }));
    await user.click(
      screen.getByRole('button', { name: 'Sign out & reset demo' }),
    );
    expect(signout).toHaveBeenCalled();
  });
  it('distinguishes disabling, forgetting and purging memories', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    await user.click(screen.getByRole('button', { name: 'Privacy & memory' }));
    expect(
      screen.getByText('Disabled. Saved preferences remain inspectable.'),
    ).toBeVisible();
    await user.click(screen.getByLabelText('Memory retrieval'));
    expect(
      screen.getByText('Enabled locally. Preferences still take priority.'),
    ).toBeVisible();
    await user.click(
      screen.getByRole('button', { name: 'Forget Short evening sessions' }),
    );
    expect(
      screen.queryByText('Short evening sessions'),
    ).not.toBeInTheDocument();
    await user.click(
      screen.getByRole('button', { name: 'Purge all local memories' }),
    );
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    await user.click(
      screen.getByRole('button', { name: 'Purge all local memories' }),
    );
    await user.click(screen.getByRole('button', { name: 'Purge memories' }));
    expect(
      screen.getByText('No saved memories. You can preview one in Assistant.'),
    ).toBeVisible();
    expect(screen.getByLabelText('Memory retrieval')).not.toBeChecked();
  });
});
