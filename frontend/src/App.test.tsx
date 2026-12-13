import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import App from './App';
beforeEach(() => {
  window.location.hash = '';
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
});
async function login() {
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: 'Explore the demo' }));
  await user.click(
    await screen.findByRole('button', { name: 'Start my demo day' }),
  );
  return user;
}
describe('R01/R02/R08 shell journeys', () => {
  it('onboards, navigates, changes modes and resets local data on sign-out', async () => {
    render(<App />);
    const user = userEvent.setup();
    await user.click(
      screen.getByRole('button', { name: 'Preview sign-in error' }),
    );
    expect(screen.getByRole('alert')).toHaveTextContent(
      'No authentication service',
    );
    await user.type(screen.getByLabelText('Your first name'), 'andra');
    await user.click(screen.getByRole('button', { name: 'Explore the demo' }));
    await screen.findByLabelText('Timezone');
    await user.selectOptions(
      screen.getByLabelText('Timezone'),
      'Europe/London',
    );
    await user.click(screen.getByRole('button', { name: 'Back' }));
    await login();
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Alexandra',
    );
    await user.click(screen.getByRole('button', { name: 'Log 250 ml' }));
    expect(screen.getByRole('progressbar')).toHaveAttribute(
      'aria-valuenow',
      '1500',
    );
    await user.click(screen.getByRole('button', { name: 'Clock out' }));
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Time for you',
    );
    await user.click(screen.getByRole('button', { name: 'That sounds nice' }));
    expect(screen.getByText('A little reading sounds lovely.')).toBeVisible();
    await user.click(
      screen.getByRole('button', { name: 'Dismiss activity suggestion' }),
    );
    expect(screen.getByText('Enjoy the space you’ve made.')).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Resume work' }));
    await user.click(screen.getByRole('button', { name: 'Personal' }));
    await user.click(screen.getByRole('button', { name: 'Work' }));
    const nav = within(
      screen.getByRole('navigation', { name: 'Main navigation' }),
    );
    for (const name of [
      'AI assistant',
      'Habits & hydration',
      'Work journal',
      'Career growth',
      'Weekly review',
      'Personal space',
      'Adaptive planner',
    ]) {
      await user.click(nav.getByRole('link', { name }));
      expect(screen.getByRole('heading', { level: 1 })).toBeVisible();
    }
    await user.click(
      screen.getByRole('button', { name: 'Open profile settings' }),
    );
    await user.click(
      screen.getByRole('button', { name: 'Sign out & reset demo' }),
    );
    await login();
    expect(screen.getByRole('progressbar')).toHaveAttribute(
      'aria-valuenow',
      '1250',
    );
    await user.click(screen.getByRole('button', { name: 'More' }));
    await user.click(
      within(screen.getByRole('dialog')).getByRole('button', {
        name: 'Settings',
      }),
    );
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Your preferences.',
    );
  });
  it('supports mobile links, hash navigation, dashboard shortcuts and assistant memory confirmation', async () => {
    render(<App />);
    const user = await login();
    await user.click(screen.getByRole('button', { name: 'Rebalance my day' }));
    await user.click(
      within(
        screen.getByRole('navigation', { name: 'Mobile navigation' }),
      ).getByRole('link', { name: 'Today' }),
    );
    await user.click(screen.getByRole('button', { name: 'View routines' }));
    await user.click(
      within(
        screen.getByRole('navigation', { name: 'Mobile navigation' }),
      ).getByRole('link', { name: 'Today' }),
    );
    await user.click(screen.getByRole('button', { name: 'Open journal' }));
    window.location.hash = 'today';
    fireEvent(window, new HashChangeEvent('hashchange'));
    await user.click(screen.getByRole('button', { name: 'Weekly review' }));
    await user.click(
      within(
        screen.getByRole('navigation', { name: 'Main navigation' }),
      ).getByRole('link', { name: 'Today' }),
    );
    await user.click(screen.getByRole('link', { name: 'BeyondCode.' }));
    await user.click(
      within(
        screen.getByRole('navigation', { name: 'Mobile navigation' }),
      ).getByRole('link', { name: 'Assistant' }),
    );
    await user.click(
      screen.getByRole('button', { name: 'Remember a preference' }),
    );
    await user.click(screen.getByRole('button', { name: 'Send message' }));
    await user.click(
      await screen.findByRole('button', { name: 'Confirm local memory' }),
    );
    await user.click(
      screen.getByRole('button', { name: 'Dismiss notification' }),
    );
    expect(
      screen.queryByRole('button', { name: 'Dismiss notification' }),
    ).not.toBeInTheDocument();
  });
});
