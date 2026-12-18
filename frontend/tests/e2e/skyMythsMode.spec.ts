import { expect, test, type Page } from "@playwright/test";

// The acceptance text from the build plan: KJV Job 9:9.
const JOB = "Which maketh Arcturus, Orion, and Pleiades, and the chambers of the south.";

/** Paste Job 9:9, press "Find the sky myths" with no account, wait for the report. */
async function runSkyMyths(page: Page) {
  await page.goto("/");
  await page.fill("#analyze-input", JOB);
  await page.getByRole("button", { name: "Find the sky myths" }).click();
  await expect(page).toHaveURL(/\/analysis\//, { timeout: 30_000 });
  await expect(page.getByRole("heading", { name: "Sky Myths", level: 2 })).toBeVisible({
    timeout: 90_000,
  });
}

test.describe("Find the sky myths", () => {
  test.beforeEach(async ({ page }) => {
    await runSkyMyths(page);
  });

  test("Job 9:9 shows Orion and Pleiades rows, six traditions each", async ({ page }) => {
    await expect(page.getByText("Mode: Find the sky myths")).toBeVisible();

    for (const name of ["Pleiades", "Orion"]) {
      await expect(page.getByRole("heading", { name, level: 3 })).toBeVisible();
      const row = page.getByRole("list", { name: `${name} in six traditions` });
      await expect(row.getByRole("listitem")).toHaveCount(6);
      await expect(page.getByRole("link", { name: `Open the ${name} page` })).toHaveAttribute(
        "href",
        `/sky-myths/${name.toLowerCase()}`,
      );
    }
  });

  test("an empty cell says so instead of disappearing", async ({ page }) => {
    const pleiades = page.getByRole("list", { name: "Pleiades in six traditions" });
    const egyptian = pleiades.getByRole("listitem").filter({ hasText: "Egyptian" });
    await expect(egyptian.getByText("No entry")).toBeVisible();
    await expect(egyptian.getByText(/securely attested/i)).toBeVisible();
  });

  test("no date means no computed sky, and the report says why", async ({ page }) => {
    await expect(
      page.getByText(/No sky positions computed\. The report found no date or era/),
    ).toBeVisible();
  });

  test("an anonymous reader gets the free-plan lock, with names and sources kept", async ({
    page,
  }) => {
    const orion = page.getByRole("list", { name: "Orion in six traditions" });
    // The native name is the public Sky Myths page's, so it stays; the readings lock.
    await expect(orion.getByText(/^Sah \(/)).toBeVisible();
    await expect(orion.getByText("Held back on the free plan.").first()).toBeVisible();
    await expect(page.getByText(/Interpretations are held back on the free plan/)).toBeVisible();
  });

  test("offline, the model's reading is reported as unavailable, not faked", async ({ page }) => {
    const box = page.getByRole("region", { name: "Text analysis" });
    await expect(box.getByText(/needs a language model/)).toBeVisible();
  });
});
