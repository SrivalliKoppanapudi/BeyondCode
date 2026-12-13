import { spawnSync } from 'node:child_process';
import console from 'node:console';
import process from 'node:process';

const version = spawnSync('gitleaks', ['version'], { encoding: 'utf8' });
if (version.status !== 0 || version.stdout.trim() !== '8.30.1') {
  console.error('Install Gitleaks CLI 8.30.1 and make it available on PATH.');
  process.exit(1);
}
const scan = spawnSync(
  'gitleaks',
  ['git', '--staged', '--redact=100', '--no-banner'],
  {
    stdio: 'inherit',
  },
);
process.exit(scan.status ?? 1);
