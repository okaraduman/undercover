import { expect, test } from "@playwright/test";

interface ClaimSummary {
  claim_id: string;
  status: string;
}

test("the queue shows every claim in order, with a count for each state", async ({
  page,
  request,
}) => {
  await page.goto("/");
  const rows = page.locator("tbody tr");
  await expect(rows).toHaveCount(25);
  await expect(rows.first()).toContainText("CLM-1001");
  await expect(rows.last()).toContainText("CLM-1025");

  const claims = (await (
    await request.get("/api/claims")
  ).json()) as ClaimSummary[];
  for (const status of [
    "waiting",
    "in_progress",
    "awaiting_sign_off",
    "decided",
  ]) {
    const count = claims.filter((claim) => claim.status === status).length;
    await expect(page.getByTestId(`count-${status}`)).toHaveText(String(count));
  }
});

test("a claim the agent starts shows as in progress without a reload", async ({
  page,
  request,
}) => {
  await page.goto("/");
  const row = page.getByRole("row").filter({ hasText: "CLM-1025" });
  await expect(row).toContainText("Waiting");
  expect((await request.post("/api/claims/CLM-1025/start")).ok()).toBe(true);
  await expect(row).toContainText("In progress");
});
