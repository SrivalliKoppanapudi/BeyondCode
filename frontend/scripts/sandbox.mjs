import { chromium, expect } from '@playwright/test';
import console from 'node:console';
import { URL } from 'node:url';
const browser = await chromium.launch();
try {
  const offset = (new Date().getUTCHours() + 24 - 14) % 24;
  const timezoneId =
    offset <= 12 ? 'Etc/GMT+' + offset : 'Etc/GMT-' + (24 - offset);
  const page = await browser.newPage({
    timezoneId,
    viewport: { width: 1190, height: 960 },
  });
  page.setDefaultTimeout(15000);
  page.on('pageerror', (error) => console.error(error.message));
  page.on('response', (r) => {
    if (!r.ok())
      console.log(
        r.status(),
        new URL(r.url()).pathname.split('/').slice(0, 4).join('/'),
      );
  });
  page.on('dialog', (d) => d.accept());
  const click = (name) =>
    page.getByRole('button', { name, exact: true }).click();
  const fill = (name, value) =>
    page.getByLabel(name, { exact: true }).fill(value);
  const visible = (text) =>
    expect(page.getByText(text, { exact: false }).first()).toBeVisible({
      timeout: 15000,
    });
  const snap = (name) =>
    page.screenshot({
      path: '../docs/evidence/' + name + '.png',
      fullPage: true,
    });
  await page.goto('http://127.0.0.1:8017');
  await click('Open sandbox');
  if (
    await page
      .getByText('Set up your day')
      .or(page.getByText('Clock out'))
      .or(page.getByText('Resume work'))
      .first()
      .waitFor()
      .then(() => page.getByText('Set up your day').isVisible())
  ) {
    await fill('Interests, comma separated', 'Guitar');
    await page.getByLabel('Enable reminders').check();
    await page.getByLabel('Allow memory storage and retrieval').check();
    await page.getByLabel('Index journal locally').check();
    await click('Save preferences');
  }
  await click('Planner');
  if (!(await page.getByText(/Practice guitar/).count())) {
    await fill('Activity', 'Practice guitar');
    await fill('Start', '19:00');
    await fill('End', '19:30');
    await click('Add activity');
    await visible('Practice guitar');
  }
  if (!(await page.getByText(/21:00.*Practice guitar/).count())) {
    await click('Link reminder');
    await visible('Reminder linked');
    await fill('Busy until', '21:00');
    await click('Preview changes');
    await visible('Moved past');
    await snap('proposal');
    await click('Approve');
    await visible('Plan approved');
  }
  await visible('21:00');
  await click('Today');
  await expect(page.getByText(/Practice guitar/)).toHaveCount(2);
  await expect(page.getByText(/Practice guitar/).first()).toContainText(
    '21:00',
  );
  await expect(page.getByText(/Practice guitar/).last()).toContainText(
    /(?:21:00|9:00:00\s*PM)/i,
  );
  await click('Routines');
  if (!(await page.getByText('Log serving').count())) {
    await fill('Habit', 'Water');
    await fill('Water target (optional ml)', '1200');
    await fill('Serving (ml)', '200');
    await click('Add habit');
  }
  await click('Log serving');
  await visible('Undo last log');
  await click('Undo last log');
  await visible('Log undone');
  await fill('Reminder', 'Pack lunch');
  await fill('Time', '18:00');
  await click('Preview reminder');
  await visible('Pack lunch');
  await click('Journal');
  await fill('Work note', 'Reviewed pagination tests');
  await click('Save note');
  await visible('Reviewed pagination tests');
  await click('Summarize through today');
  await visible('Summary ready');
  await fill('Find work notes', 'pagination');
  await click('Search');
  await visible('Search complete');
  await expect(
    page.getByText('Reviewed pagination tests', { exact: true }),
  ).toHaveCount(2);
  await snap('semantic');
  await click('Memory');
  await fill('Memory', 'Short practice sessions');
  await click('Review memory');
  await visible('Forget');
  await page.reload();
  await click('Open sandbox');
  await click('Memory');
  await visible('Short practice sessions');
  await fill('Recall memories', 'short practice');
  await click('Search');
  await visible('Search complete');
  await expect(
    page.getByText('Short practice sessions', { exact: true }),
  ).toHaveCount(2);
  await click('Forget');
  await visible('Removed');
  await fill('Recall memories', 'short practice');
  await click('Search');
  await visible('No matching sources.');
  await click('Assistant');
  await fill('Find free resources', 'python programming');
  await click('Search');
  await visible('Python tutorial');
  await click('Today');
  await snap('today');
  await click('Clock out');
  await visible('Optional');
  await page.setViewportSize({ width: 390, height: 844 });
  await snap('personal');
  expect(
    await page.evaluate(() => globalThis.document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await click('Resume work');
  await visible('Clock out');
  console.log('Sandbox journey passed');
} finally {
  await browser.close();
}
