import { expect, test } from "@playwright/test";

/**
 * The Sky Myths explainer. Static pages built from data/astromyth.json, so these need no
 * API, but they run against the real production build like every other e2e test.
 */

test.describe("sky myths", () => {
  test("the index shows a card for each of the eight objects", async ({ page }) => {
    await page.goto("/sky-myths");
    await expect(page.getByRole("heading", { level: 1, name: "Sky myths" })).toBeVisible();
    const cards = page.getByRole("list", { name: "Sky objects" }).getByRole("listitem");
    await expect(cards).toHaveCount(8);
    await cards.filter({ hasText: "Orion" }).getByRole("link").click();
    await expect(page).toHaveURL(/\/sky-myths\/orion$/);
  });

  test("switching tradition changes the native name", async ({ page }) => {
    await page.goto("/sky-myths/orion");
    const visibleName = () => page.locator('[role="tabpanel"]:not([hidden]) h2');
    await expect(visibleName()).toHaveText("MUL.SIPA.ZI.AN.NA");
    await page.getByRole("tab", { name: "Chinese" }).click();
    await expect(visibleName()).not.toHaveText("MUL.SIPA.ZI.AN.NA");
    await expect(visibleName()).toContainText("參");
  });

  test("moving the slider changes the year and the pole star", async ({ page }) => {
    await page.goto("/sky-myths/orion");
    const slider = page.getByRole("slider");
    // The page opens on the first tradition's epoch, 1000 BCE, when Kochab was nearest
    // the pole (the plan's preview: 6.5 degrees).
    await expect(slider).toHaveAccessibleName("Sky in 1000 BCE");
    await expect(page.getByTestId("pole-star")).toHaveText("Kochab, 6.5° from the pole");

    await slider.focus();
    await page.keyboard.press("End");
    await expect(slider).toHaveAccessibleName("Sky in 2000 CE");
    await expect(page.getByTestId("pole-star")).toHaveText("Polaris, 0.7° from the pole");

    await page.keyboard.press("Home");
    await expect(slider).toHaveAccessibleName("Sky in 3000 BCE");
    await expect(page.getByTestId("pole-star")).toContainText("Thuban");
  });

  test("an empty cell renders and says why", async ({ page }) => {
    await page.goto("/sky-myths/pleiades");
    await page.getByRole("tab", { name: "Egyptian" }).click();
    const panel = page.locator('[role="tabpanel"]:not([hidden])');
    await expect(panel.getByText("NO ENTRY", { exact: true })).toBeVisible();
    await expect(
      panel.getByText("No securely attested Egyptian name for these stars in the sources we use."),
    ).toBeVisible();
  });

  test("every panel carries its claim types and the review note", async ({ page }) => {
    await page.goto("/sky-myths/sirius");
    await page.getByRole("tab", { name: "Egyptian" }).click();
    const panel = page.locator('[role="tabpanel"]:not([hidden])');
    await expect(panel.getByText("Scholars argue")).toBeVisible();
    await expect(panel.getByText("Tradition holds")).toBeVisible();
    await expect(panel.getByText("Calculation")).toBeVisible();
    await expect(
      panel.getByText("This summary hasn't been checked against its source yet."),
    ).toBeVisible();
    // Sirius is the one star with a sourced visibility value, so Memphis gets a date.
    await expect(panel.getByText(/First dawn appearance around \d+ \w+ \(Julian\)/)).toBeVisible();
  });

  test("the header links to the explainer, and crawlers can find it", async ({ page, request }) => {
    await page.goto("/about");
    await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Sky myths" }).click();
    await expect(page).toHaveURL(/\/sky-myths$/);

    const sitemap = await (await request.get("/sitemap.xml")).text();
    expect(sitemap).toContain("/sky-myths/orion");
    const robots = await (await request.get("/robots.txt")).text();
    expect(robots).toMatch(/Sitemap: .*\/sitemap\.xml/);
  });
});
