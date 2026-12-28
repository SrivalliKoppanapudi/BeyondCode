import { test, expect } from '@playwright/test';
import { expectNoHorizontalOverflow } from './overflow-diagnostics';
test('R15 narrow header keeps mode controls usable on assistant and planner', async ({
  page,
}, testInfo) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Explore the demo' }).click();
  await page.getByRole('button', { name: 'Start my demo day' }).click();
  await page.setViewportSize({ width: 320, height: 800 });
  for (const route of ['assistant', 'planner']) {
    await page.evaluate((value) => {
      location.hash = value;
    }, route);
    await expect(page.locator('main')).toHaveAttribute('data-page', route);
    await expectNoHorizontalOverflow(page, testInfo, `header-${route}`);
    await page.getByRole('button', { name: 'Personal', exact: true }).click();
    await expect(page.locator('.app')).toHaveAttribute(
      'data-theme',
      'personal',
    );
    await page.getByRole('button', { name: 'Work', exact: true }).click();
    await expect(page.locator('.app')).toHaveAttribute('data-theme', 'work');
  }
});
test('R15 all screens fit narrow viewports and retain usable text at 200 percent', async ({
  page,
}, testInfo) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/');
  await page.getByRole('button', { name: 'Explore the demo' }).click();
  await page.getByRole('button', { name: 'Start my demo day' }).click();
  for (const route of [
    'today',
    'assistant',
    'routines',
    'journal',
    'planner',
    'growth',
    'personal',
    'review',
    'settings',
  ]) {
    await page.evaluate((route) => {
      window.location.hash = route;
    }, route);
    await expect(page.locator('main')).toHaveAttribute('data-page', route);
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.setViewportSize({ width: 320, height: 800 });
    await expectNoHorizontalOverflow(page, testInfo, route);
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.evaluate(() => {
    window.location.hash = 'today';
    document.documentElement.style.fontSize = '200%';
  });
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: `test-results/${testInfo.project.name}-text-zoom.png`,
    fullPage: true,
  });
  expect(errors).toEqual([]);
});
test('R01/R02/R05/R07/R08 desktop and mobile prototype journey', async ({
  page,
}, testInfo) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Explore the demo' }).click();
  await page.getByRole('button', { name: 'Start my demo day' }).click();
  await expect(
    page.getByRole('heading', { name: 'Good afternoon, Alex.' }),
  ).toBeVisible();
  await page.screenshot({
    path: `test-results/${testInfo.project.name}-today.png`,
    fullPage: true,
  });
  await page.getByRole('button', { name: 'Log 250 ml' }).click();
  await expect(
    page.getByRole('progressbar', { name: 'Daily hydration' }),
  ).toHaveAttribute('aria-valuenow', '1500');
  await page.getByRole('button', { name: 'Rebalance my day' }).click();
  await page.getByRole('button', { name: 'Approve revision' }).click();
  await page.getByRole('button', { name: 'Cancel', exact: true }).click();
  await page.getByLabel('Preview a state').selectOption('stale');
  await expect(
    page.getByRole('button', { name: 'Approve revision' }),
  ).toBeDisabled();
  await page.getByRole('button', { name: 'Refresh proposal' }).click();
  await page.screenshot({
    path: `test-results/${testInfo.project.name}-planner.png`,
    fullPage: true,
  });
  await page.getByRole('button', { name: 'Approve revision' }).click();
  await page.getByRole('button', { name: 'Confirm revision' }).click();
  await expect(page.getByText('Your demo evening is updated.')).toBeVisible();
  await page.getByRole('button', { name: 'Personal', exact: true }).click();
  await expect(page.locator('.app')).toHaveAttribute('data-theme', 'personal');
  await page.keyboard.press('Tab');
  expect(await page.evaluate(() => document.activeElement?.tagName)).not.toBe(
    'BODY',
  );
  await page.setViewportSize({ width: 320, height: 800 });
  await expectNoHorizontalOverflow(page, testInfo, 'planner-personal');
  await page.screenshot({
    path: `test-results/${testInfo.project.name}-320px.png`,
    fullPage: true,
  });
});

test('R02 appearance, responsive layout, and fixed sidebar', async ({
  page,
}, testInfo) => {
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Explore the demo' }).click();
  await page.getByRole('button', { name: 'Start my demo day' }).click();
  const app = page.locator('.app');
  await expect(app).toHaveAttribute('data-appearance', 'dark');
  for (const mode of ['Work', 'Personal']) {
    await page.getByRole('button', { name: mode, exact: true }).click();
    for (const theme of ['dark', 'light']) {
      if ((await app.getAttribute('data-appearance')) !== theme)
        await page
          .getByRole('button', { name: `Switch to ${theme} appearance` })
          .click();
      await expect(app).toHaveAttribute('data-theme', mode.toLowerCase());
      await expect(app).toHaveAttribute('data-appearance', theme);
      const colors = await app.evaluate((el) => {
        const style = getComputedStyle(el);
        return [
          style.getPropertyValue('--ink').trim(),
          style.getPropertyValue('--surface').trim(),
        ];
      });
      const luminance = (hex: string) => {
        // Vite compresses six-digit colors such as #ffffff to #fff.
        expect(hex).toMatch(/^#(?:[\da-f]{3}|[\da-f]{6})$/i);
        const rgb =
          hex.length === 4 ? hex.slice(1).replace(/./g, '$&$&') : hex.slice(1);
        const components = rgb.match(/.{2}/g) ?? [];
        expect(components).toHaveLength(3);
        return components
          .map((part) => parseInt(part, 16) / 255)
          .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2))
          .reduce(
            (sum, v, i) => sum + v * ([0.2126, 0.7152, 0.0722][i] ?? 0),
            0,
          );
      };
      const [a, b] = colors.map(luminance).sort((x, y) => y - x);
      expect(((a ?? 0) + 0.05) / ((b ?? 0) + 0.05)).toBeGreaterThanOrEqual(4.5);
    }
  }
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      `${width}px`,
    ).toBe(true);
  }
  await page.evaluate(() => {
    location.hash = 'planner';
  });
  await expect(page.locator('main')).toHaveAttribute('data-page', 'planner');
  await page.evaluate(() => window.scrollTo(0, 400));
  expect(
    await page
      .locator('.sidebar')
      .evaluate((el) => Math.round(el.getBoundingClientRect().top)),
  ).toBe(0);
  await page.evaluate(() => {
    location.hash = 'settings';
  });
  await page.getByRole('button', { name: 'Appearance', exact: true }).click();
  await page.getByLabel('System', { exact: true }).check();
  await expect(app).toHaveAttribute('data-appearance', 'dark');
  await page.emulateMedia({ colorScheme: 'light' });
  await expect(app).toHaveAttribute('data-appearance', 'light');
  await page.getByLabel('Dark', { exact: true }).check();
  await page.reload();
  await page.getByRole('button', { name: 'Explore the demo' }).click();
  await page.getByRole('button', { name: 'Start my demo day' }).click();
  await expect(app).toHaveAttribute('data-appearance', 'dark');
  await page.keyboard.press('Tab');
  expect(await page.evaluate(() => document.activeElement?.tagName)).not.toBe(
    'BODY',
  );
  for (const theme of ['dark', 'light']) {
    if ((await app.getAttribute('data-appearance')) !== theme)
      await page
        .getByRole('button', { name: `Switch to ${theme} appearance` })
        .click();
    await page.screenshot({
      path: `test-results/${testInfo.project.name}-today-${theme}.png`,
      fullPage: true,
    });
  }
});
