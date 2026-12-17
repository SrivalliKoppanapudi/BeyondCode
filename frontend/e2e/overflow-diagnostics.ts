import { expect, type Page, type TestInfo } from '@playwright/test';

export async function expectNoHorizontalOverflow(
  page: Page,
  testInfo: TestInfo,
  label: string,
): Promise<void> {
  const fits = await page.evaluate(
    () => document.documentElement.scrollWidth <= window.innerWidth,
  );

  if (!fits) {
    try {
      const report = await page.evaluate(() => {
        function describe(element: Element) {
          const rect = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          const path: string[] = [];
          for (
            let current: Element | null = element;
            current;
            current = current.parentElement
          ) {
            const siblings = current.parentElement
              ? Array.from(current.parentElement.children).filter(
                  (sibling) => sibling.tagName === current?.tagName,
                )
              : [current];
            path.unshift(
              `${current.tagName.toLowerCase()}:nth-of-type(${siblings.indexOf(current) + 1})`,
            );
          }
          return {
            selector: path.join(' > '),
            className: element.getAttribute('class') ?? '',
            rect: {
              x: rect.x,
              y: rect.y,
              top: rect.top,
              right: rect.right,
              bottom: rect.bottom,
              left: rect.left,
              width: rect.width,
              height: rect.height,
            },
            styles: {
              display: style.display,
              fontFamily: style.fontFamily,
              fontSize: style.fontSize,
              whiteSpace: style.whiteSpace,
              width: style.width,
              minWidth: style.minWidth,
              overflow: style.overflow,
              overflowX: style.overflowX,
              flexShrink: style.flexShrink,
              flexBasis: style.flexBasis,
              gridTemplateColumns: style.gridTemplateColumns,
              gridTemplateRows: style.gridTemplateRows,
              gridColumn: style.gridColumn,
              gridRow: style.gridRow,
            },
          };
        }

        return {
          innerWidth: window.innerWidth,
          clientWidth: document.documentElement.clientWidth,
          scrollWidth: document.documentElement.scrollWidth,
          elements: Array.from(document.querySelectorAll('*'))
            .filter((element) => {
              const rect = element.getBoundingClientRect();
              const style = getComputedStyle(element);
              return (
                rect.width > 0 &&
                rect.height > 0 &&
                style.visibility === 'visible' &&
                style.display !== 'none' &&
                (rect.left < 0 || rect.right > window.innerWidth)
              );
            })
            .map((element) => ({
              ...describe(element),
              parent: element.parentElement
                ? describe(element.parentElement)
                : null,
            })),
        };
      });
      const json = JSON.stringify({ label, ...report }, null, 2);
      console.error(`Horizontal overflow diagnostics:\n${json}`);
      await testInfo.attach(
        `horizontal-overflow-${label.replace(/[^a-z0-9-]+/gi, '-')}`,
        {
          body: Buffer.from(json),
          contentType: 'application/json',
        },
      );
    } catch (error) {
      console.error(
        'Could not collect horizontal overflow diagnostics:',
        error,
      );
    }
  }

  expect(fits, label).toBe(true);
}
