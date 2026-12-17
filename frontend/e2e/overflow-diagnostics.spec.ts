import { expect, test } from '@playwright/test';
import { expectNoHorizontalOverflow } from './overflow-diagnostics';

// The CI failures use desktop Chromium resized to 320px; mobile emulation can
// expand its layout viewport to fit the synthetic wide element.
test.use({ isMobile: false, hasTouch: false });

test('R15 overflow diagnostics attach evidence and preserve the failure', async ({
  page,
}, testInfo) => {
  await page.setViewportSize({ width: 320, height: 800 });
  await page.setContent(
    '<meta name="viewport" content="width=device-width, initial-scale=1"><main><div class="wide" style="width: 500px">Wide</div></main>',
  );

  await expect(
    expectNoHorizontalOverflow(page, testInfo, 'synthetic overflow'),
  ).rejects.toThrow();

  const attachment = testInfo.attachments.find(
    (item) => item.name === 'horizontal-overflow-synthetic-overflow',
  );
  expect(attachment?.contentType).toBe('application/json');
  const report = JSON.parse(attachment?.body?.toString() ?? 'null') as {
    innerWidth: number;
    clientWidth: number;
    scrollWidth: number;
    elements: Array<{
      selector: string;
      className: string;
      rect: { right: number };
      styles: { fontFamily: string; gridTemplateColumns: string };
      parent: { selector: string } | null;
    }>;
  };
  expect(report.innerWidth).toBe(320);
  expect(report.clientWidth).toBe(320);
  expect(report.scrollWidth).toBeGreaterThan(320);
  const element = report.elements.find((item) => item.className === 'wide');
  expect(element?.rect.right).toBeGreaterThan(320);
  expect(element?.selector).toContain('div');
  expect(element?.styles.fontFamily).toBeTruthy();
  expect(element?.styles.gridTemplateColumns).toBeTruthy();
  expect(element?.parent?.selector).toContain('main');

  await page.setContent('<main>Fits</main>');
  const count = testInfo.attachments.length;
  await expectNoHorizontalOverflow(page, testInfo, 'fits');
  expect(testInfo.attachments).toHaveLength(count);
});
