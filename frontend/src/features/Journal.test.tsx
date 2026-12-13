import { useState } from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { Journal } from './Journal';
import { notes } from '@/lib/mock-data';
function Harness() {
  const [items, setItems] = useState(notes);
  return <Journal notes={items} setNotes={setItems} announce={vi.fn()} />;
}
describe('R06/R12 journal', () => {
  it('adds, edits and deletes source notes with validation', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    await user.click(screen.getByRole('button', { name: 'Add note' }));
    await user.click(screen.getByRole('button', { name: 'Save local note' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Add a title');
    await user.type(screen.getByLabelText('Title'), 'A small win');
    await user.type(
      screen.getByLabelText('Work note'),
      'Documented the caching decision.',
    );
    await user.type(screen.getByLabelText('Minutes worked (optional)'), '20');
    await user.click(screen.getByRole('button', { name: 'Save local note' }));
    expect(screen.getByText('A small win')).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Edit A small win' }));
    await user.clear(screen.getByLabelText('Title'));
    await user.type(screen.getByLabelText('Title'), 'A useful lesson');
    await user.click(screen.getByRole('button', { name: 'Save local note' }));
    await user.click(
      screen.getByRole('button', { name: 'Delete A useful lesson' }),
    );
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.getByText('A useful lesson')).toBeVisible();
    await user.click(
      screen.getByRole('button', { name: 'Delete A useful lesson' }),
    );
    await user.click(
      within(screen.getByRole('dialog')).getByRole('button', {
        name: 'Delete note',
      }),
    );
    expect(screen.queryByText('A useful lesson')).not.toBeInTheDocument();
  });
  it('distinguishes no match and unavailable and compiles source facts', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    await user.type(screen.getByLabelText('Search journal'), 'astronomy');
    expect(screen.getByText('No matching notes found.')).toBeVisible();
    expect(
      screen.getByRole('button', { name: 'Preview summary' }),
    ).toBeDisabled();
    await user.clear(screen.getByLabelText('Search journal'));
    await user.click(
      screen.getByRole('button', { name: 'Preview unavailable state' }),
    );
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Search is unavailable',
    );
    await user.click(
      screen.getByRole('button', { name: 'Restore search preview' }),
    );
    await user.type(screen.getByLabelText('Search journal'), 'latency');
    await user.type(screen.getByLabelText('Filter by date'), '2026-12-09');
    await user.click(screen.getByRole('button', { name: 'Preview summary' }));
    expect(
      within(screen.getByRole('dialog')).getByText('A faster path to the data'),
    ).toBeVisible();
    const write = vi.spyOn(navigator.clipboard, 'writeText');
    write.mockResolvedValueOnce();
    await user.click(screen.getByRole('button', { name: 'Copy summary' }));
    expect(write).toHaveBeenCalled();
    write.mockRejectedValueOnce(new Error('unavailable'));
    await user.click(screen.getByRole('button', { name: 'Copy summary' }));
  });
});
