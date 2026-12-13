import { Component, type ReactNode } from 'react';
import { Button } from './ui/button';
import { recordUiEvent } from '@/lib/telemetry';
export class ErrorBoundary extends Component<
  { children: ReactNode; onReset: () => void },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch() {
    recordUiEvent({ operation: 'render', outcome: 'failed', duration: 0 });
  }
  render() {
    return this.state.failed ? (
      <main className="p-8">
        <div role="alert" className="notice warning">
          <div>
            <h1>The preview hit a snag.</h1>
            <p>Reload the demo to start again. Temporary edits will reset.</p>
          </div>
          <Button onClick={this.props.onReset}>Reload demo</Button>
        </div>
      </main>
    ) : (
      this.props.children
    );
  }
}
