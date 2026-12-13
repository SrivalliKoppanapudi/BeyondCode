import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { Assistant } from './Assistant';
describe('R03/R13/R14 assistant', () => {
  it('confirms only explicit memories and supports rejection, resource abstention and failure recovery', async () => {
    const user = userEvent.setup();
    const save = vi.fn();
    const planner = vi.fn();
    render(<Assistant onPlanner={planner} onMemory={save} />);
    await user.click(
      screen.getByRole('button', { name: 'My workday is running late' }),
    );
    expect(planner).toHaveBeenCalled();
    await user.click(
      screen.getByRole('button', { name: 'Remember a preference' }),
    );
    await user.click(screen.getByRole('button', { name: 'Send message' }));
    expect(await screen.findByText('Memory preview')).toBeVisible();
    expect(save).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: 'Reject' }));
    await user.click(
      screen.getByRole('button', { name: 'Remember a preference' }),
    );
    await user.click(screen.getByRole('button', { name: 'Send message' }));
    await user.click(
      await screen.findByRole('button', { name: 'Confirm local memory' }),
    );
    expect(save).toHaveBeenCalledWith('I prefer short evening study sessions');
    await user.type(screen.getByLabelText('Find a resource'), 'astronomy');
    expect(screen.getByText('No matching resource.')).toBeVisible();
    await user.click(screen.getByLabelText('Simulate response failure'));
    await user.type(
      screen.getByLabelText('Message the assistant'),
      'Help with my day',
    );
    await user.click(screen.getByRole('button', { name: 'Send message' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'message is preserved',
    );
    expect(screen.getByLabelText('Message the assistant')).toHaveValue(
      'Help with my day',
    );
    await user.click(screen.getByLabelText('Simulate response failure'));
    await user.click(screen.getByRole('button', { name: 'Retry' }));
    expect(
      await screen.findByText(
        'This prototype uses scripted responses. You can explore a plan revision or browse the sample resources.',
      ),
    ).toBeVisible();
  });
});
