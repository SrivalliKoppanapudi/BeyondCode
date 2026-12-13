import { describe, it, expect } from 'vitest';
import { recordUiEvent, readUiEvents } from './telemetry';
describe('R15 content-free local telemetry', () => {
  it('allowlists fields, bounds retention, and retains no raw input', () => {
    const input = {
      operation: 'interaction' as const,
      outcome: 'activated' as const,
      duration: 12,
      note: 'PRIVATE_CANARY',
      token: 'SECRET_CANARY',
    };
    recordUiEvent(input);
    expect(JSON.stringify(readUiEvents())).not.toMatch(/CANARY/);
    expect(readUiEvents().at(-1)).toMatchObject({
      operation: 'interaction',
      outcome: 'activated',
      duration: 12,
    });
    for (let index = 0; index < 110; index++) recordUiEvent(input);
    expect(readUiEvents()).toHaveLength(100);
    expect(readUiEvents()[0]).toHaveProperty('request_id');
  });
});
