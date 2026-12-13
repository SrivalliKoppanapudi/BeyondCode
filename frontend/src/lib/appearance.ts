export type Appearance = 'light' | 'dark' | 'system';
export function readAppearance(value: string | null): Appearance {
  return value === 'light' || value === 'dark' ? value : 'system';
}
export function resolveAppearance(
  value: Appearance,
  dark: boolean,
): 'light' | 'dark' {
  return value === 'system' ? (dark ? 'dark' : 'light') : value;
}
