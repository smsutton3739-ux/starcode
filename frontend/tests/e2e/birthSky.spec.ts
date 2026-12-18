import { expect, test, type Page } from "@playwright/test";

/**
 * Birth Sky against the real API. Which panels open is decided by the server, so these
 * tests sign in for real (the admin that scripts/e2e-backend.sh creates) rather than
 * stubbing a response: a stub would test only that the page draws what it is given.
 */

const API = `${process.env.E2E_API_URL ?? "http://127.0.0.1:8100"}/api/v1`;
const ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL ?? "e2e-admin@starcode-test.org";
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? "e2e-only-admin-password";

async function signInAsAdmin(page: Page) {
  const response = await page.request.post(`${API}/auth/login`, {
    data: { email: ADMIN_EMAIL, password: ADMIN_PASSWORD },
  });
  expect(response.ok()).toBeTruthy();
  const { access_token, refresh_token } = await response.json();
  await page.addInitScript(
    ([access, refresh]) => {
      localStorage.setItem("starcode.access_token", access);
      localStorage.setItem("starcode.refresh_token", refresh);
    },
    [access_token, refresh_token],
  );
}

async function showSky(page: Page, date = "1990-10-04", time = "12:00") {
  await page.goto("/birth-sky");
  await page.getByLabel("Birth date").fill(date);
  await page.getByLabel("Time (optional)").fill(time);
  await page.getByLabel("Time zone").selectOption("UTC");
  await page.getByRole("button", { name: "Show my sky" }).click();
  await expect(page.getByRole("heading", { name: "4 October 1990, 12:00 UT" })).toBeFocused();
}

const panels = (page: Page) => page.getByTestId("birth-sky-panel");

test.describe("birth sky", () => {
  test("an anonymous visitor sees one open panel and five locked", async ({ page }) => {
    await showSky(page);
    await expect(panels(page)).toHaveCount(6);
    await expect(page.locator('[data-testid="birth-sky-panel"][data-locked="false"]')).toHaveCount(1);
    await expect(page.locator('[data-testid="birth-sky-panel"][data-locked="true"]')).toHaveCount(5);

    const babylonian = page.locator('[data-panel="babylonian"]');
    await expect(babylonian.getByText("FREE", { exact: true })).toBeVisible();
    await expect(babylonian.getByText("Seen from Babylon")).toBeVisible();
    await expect(babylonian.getByText("Calculation")).toBeVisible();
    await expect(babylonian.getByText("Tradition holds")).toBeVisible();

    const egyptian = page.locator('[data-panel="egyptian"]');
    await expect(egyptian.getByText("LOCKED", { exact: true })).toBeVisible();
    await expect(egyptian.getByText("This sky is part of the paid plan.")).toBeVisible();
    await expect(egyptian.getByRole("link", { name: "See plans" })).toHaveAttribute(
      "href",
      "/pricing",
    );
  });

  test("an administrator sees all six", async ({ page }) => {
    await signInAsAdmin(page);
    await showSky(page);
    await expect(page.locator('[data-testid="birth-sky-panel"][data-locked="false"]')).toHaveCount(6);
    // The design's cross-check values for this date (not tuned to: computed, then read).
    await expect(page.locator('[data-panel="chinese"]')).toContainText("壁 Bì");
    await expect(page.locator('[data-panel="maya"]')).toContainText("12.18.17.8.6");
    await expect(page.locator('[data-panel="egyptian"]')).toContainText("12 Mechir");
  });

  test("sky objects link to their sky-myth pages", async ({ page }) => {
    await showSky(page);
    await page.locator('[data-panel="babylonian"]').getByRole("link", { name: "Pleiades" }).first().click();
    await expect(page).toHaveURL(/\/sky-myths\/pleiades$/);
  });

  test("the date stays out of the URL", async ({ page }) => {
    await showSky(page);
    expect(page.url()).not.toContain("1990");
  });
});
