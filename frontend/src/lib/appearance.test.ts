import { describe, expect, it, vi } from 'vitest';
import { readAppearance, resolveAppearance } from './appearance';

describe('R02 appearance preferences', () => {
  it('uses system preference and accepts only valid stored choices', () => {
    expect(resolveAppearance('system', true)).toBe('dark');
    expect(resolveAppearance('system', false)).toBe('light');
    expect(resolveAppearance('light', true)).toBe('light');
    expect(resolveAppearance('dark', false)).toBe('dark');
    expect(readAppearance('dark')).toBe('dark');
    expect(readAppearance('invalid')).toBe('system');
    expect(readAppearance(null)).toBe('system');
    vi.restoreAllMocks();
  });
});
