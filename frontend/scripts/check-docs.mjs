import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import process from 'node:process';
const root = resolve(import.meta.dirname, '../..');
const files = [
  ...readdirSync(root)
    .filter((file) => file.endsWith('.md'))
    .map((file) => resolve(root, file)),
  ...readdirSync(resolve(root, 'docs'))
    .filter((file) => file.endsWith('.md'))
    .map((file) => resolve(root, 'docs', file)),
  ...readdirSync(resolve(root, 'docs/evidence'))
    .filter((file) => file.endsWith('.md'))
    .map((file) => resolve(root, 'docs/evidence', file)),
];
const failures = [];
for (const file of files) {
  const text = readFileSync(file, 'utf8');
  const lines = text.split(/\r?\n/);
  let fence = false;
  let columns = 0;
  for (const [index, line] of lines.entries()) {
    if (/^\s*```/.test(line)) {
      fence = !fence;
      continue;
    }
    if (fence) continue;
    if (line.trim().startsWith('|')) {
      const cells = line
        .trim()
        .replace(/^\||\|$/g, '')
        .split(/(?<!\\)\|/);
      if (!columns) columns = cells.length;
      if (cells.length !== columns)
        failures.push(`${file}:${index + 1}: table column mismatch`);
      if (
        lines[index + 1]?.trim().startsWith('|') &&
        !lines[index - 1]?.trim().startsWith('|')
      ) {
        const separators = lines[index + 1]
          .trim()
          .replace(/^\||\|$/g, '')
          .split('|');
        if (!separators.every((cell) => /^\s*:?-{3,}:?\s*$/.test(cell)))
          failures.push(`${file}:${index + 2}: invalid table separator`);
      }
    } else columns = 0;
    for (const match of line.matchAll(/\[[^\]]*\]\(([^)]+)\)/g)) {
      const href = match[1];
      if (!href || /^(https?:|mailto:|#)/.test(href)) continue;
      const target = decodeURIComponent(href.split('#')[0]);
      if (!existsSync(resolve(dirname(file), target)))
        failures.push(`${file}:${index + 1}: broken relative link ${href}`);
    }
  }
  if (fence) failures.push(`${file}: unclosed fenced block`);
}
if (failures.length) {
  process.stderr.write(failures.join('\n') + '\n');
  process.exitCode = 1;
} else
  process.stdout.write(
    `Validated tables, relative links and fenced blocks in ${files.length} Markdown files.\n`,
  );
