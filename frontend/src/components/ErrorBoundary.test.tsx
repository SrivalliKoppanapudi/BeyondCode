import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { ErrorBoundary } from './ErrorBoundary';
function Broken(): never {
  throw new Error('PRIVATE_CANARY');
}
describe('R15 recoverable UI boundary', () => {
  it('shows a safe fallback without exporting raw errors', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const reset = vi.fn();
    render(
      <ErrorBoundary onReset={reset}>
        <Broken />
      </ErrorBoundary>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent(
      'The preview hit a snag.',
    );
    expect(screen.queryByText('PRIVATE_CANARY')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Reload demo' }));
    expect(reset).toHaveBeenCalled();
  });
});
