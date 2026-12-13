import { expect, test } from "@playwright/test";

/**
 * The front page leads with Birth Sky and keeps everything that was there before.
 * Against the real API: which panels open is the server's decision, not the page's.
 */

test.describe("the front page", () => {
  test("the birth-sky form is the first form on the page", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("form").first()).toHaveAccessibleName("Find your birth sky");
    await expect(
      page.getByRole("heading", { level: 1, name: "Your birthday, under six ancient skies." }),
    ).toBeVisible();
  });

  test("an anonymous visitor sees the Babylonian panel open and five locked", async ({ page }) => {
    await page.goto("/");
    await page.getByLabel("Birth date").fill("1990-10-04");
    await page.getByLabel("Time (optional)").fill("12:00");
    await page.getByLabel("Time zone").selectOption("UTC");
    await page.getByRole("button", { name: "Show my sky" }).click();

    // Results render in place: same page, nothing in the URL.
    await expect(page.getByRole("heading", { name: "4 October 1990, 12:00 UT" })).toBeFocused();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.locator('[data-panel="babylonian"][data-locked="false"]')).toBeVisible();
    await expect(page.locator('[data-testid="birth-sky-panel"][data-locked="true"]')).toHaveCount(5);
  });

  test("the analysis tool and both of its sections are still there", async ({ page }) => {
    await page.goto("/");
    await expect(
      page.getByRole("heading", { level: 2, name: /Paste the text\.\s*Read the sky behind it\./ }),
    ).toBeVisible();
    await expect(page.locator("#analyze-input")).toBeVisible();
    await expect(page.getByRole("button", { name: "ANALYZE" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "How a finding reads" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "What you get back" })).toBeVisible();
  });

  test("the sky myths strip links every object and the index", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 2, name: "One sky, six traditions" })).toBeVisible();
    await expect(page.getByRole("list", { name: "Sky objects" }).getByRole("listitem")).toHaveCount(8);
    await page.getByRole("link", { name: "All sky myths" }).click();
    await expect(page).toHaveURL(/\/sky-myths$/);
  });

  test("focusing the form wakes the API", async ({ page }) => {
    await page.goto("/");
    const wake = page.waitForRequest((r) => r.url().endsWith("/api/v1/health/live"));
    await page.getByLabel("Birth date").focus();
    await wake;
  });

  test("a slow first answer is explained, not left as a bare spinner", async ({ page }) => {
    // The request still goes to the real API; it is only held back, the way a sleeping
    // free-tier server would hold it.
    await page.route("**/api/v1/birth-sky", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 4000));
      await route.continue();
    });
    await page.goto("/");
    await page.getByLabel("Birth date").fill("1990-10-04");
    await page.getByLabel("Time zone").selectOption("UTC");
    await page.getByRole("button", { name: "Show my sky" }).click();
    await expect(
      page.getByText("Waking the sky engine. The first request can take up to a minute."),
    ).toBeVisible();
    await expect(page.getByTestId("birth-sky-panel")).toHaveCount(6, { timeout: 15_000 });
    await expect(page.getByText("Waking the sky engine.", { exact: false })).toHaveCount(0);
  });
});
