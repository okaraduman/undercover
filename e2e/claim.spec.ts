import { expect, test, type APIRequestContext } from "@playwright/test";

async function post(request: APIRequestContext, path: string, data?: object) {
  return request.post(`/api/claims/${path}`, { data });
}

function decision(payout: number, policySection: string) {
  return {
    decision: "approve",
    payout,
    reasons: "The documents support the claim.",
    policy_section: policySection,
  };
}

test("a claim's page shows the claim in full, with its policy and history", async ({
  page,
}) => {
  await page.goto("/claims/CLM-1001");
  await expect(page.getByRole("heading", { name: "CLM-1001" })).toBeVisible();
  await expect(page.getByText(/My flight home from Rome/)).toBeVisible();
  const items = page.getByRole("region", { name: "Items claimed" });
  await expect(items.locator("tbody tr")).toHaveCount(3);
  await expect(page.locator(".document")).toHaveCount(4);
  await expect(page.getByText("UnderCover Premium")).toBeVisible();
  await expect(
    page.getByRole("region", { name: "Claim history" }).getByText("CLM-0412"),
  ).toBeVisible();
});

test("the agent's steps and decision appear on the open page as it works", async ({
  page,
  request,
}) => {
  await page.goto("/claims/CLM-1001");
  await expect(
    page.getByText("The agent hasn't worked this claim yet."),
  ).toBeVisible();

  await post(request, "CLM-1001/start");
  await expect(
    page.getByText("The agent is working on this claim."),
  ).toBeVisible();

  await post(request, "CLM-1001/steps", {
    kind: "tool_call",
    name: "get_claim",
    content: '{"claim_id": "CLM-1001"}',
  });
  const work = page.getByRole("region", { name: "The agent's work" });
  await expect(work.getByText("Read the claim")).toBeVisible();

  await post(request, "CLM-1001/decision", decision(420, "3. Trip Delay"));
  await post(request, "CLM-1001/payment", { amount: 420 });
  const decided = page.getByRole("region", { name: "Decision" });
  await expect(decided.getByText("Approved")).toBeVisible();
  await expect(decided.getByText("Paid $420.00")).toBeVisible();
  await expect(page.locator(".claim-head")).toContainText("Decided");

  // The agent's last steps come after the decision, and still appear.
  await post(request, "CLM-1001/steps", {
    kind: "message",
    name: "agent",
    content: "Approved and paid $420.00.",
  });
  await expect(work.getByText("Approved and paid $420.00.")).toBeVisible();
});

test("a handler signs off an approval over $1,000, which pays it", async ({
  page,
  request,
}) => {
  await post(request, "CLM-1002/start");
  await post(
    request,
    "CLM-1002/decision",
    decision(1150, "5. Baggage and Personal Effects"),
  );
  const refused = await post(request, "CLM-1002/payment", { amount: 1150 });
  expect(refused.status()).toBe(403);

  await page.goto("/claims/CLM-1002");
  const decided = page.getByRole("region", { name: "Decision" });
  await expect(decided.getByText("Waiting for sign-off")).toBeVisible();
  await expect(page.locator(".claim-head")).toContainText(
    "Waiting for sign-off",
  );
  await decided.getByLabel("Handler").selectOption({ label: "Dana Whitfield" });
  await decided
    .getByRole("button", { name: "Sign off and pay $1,150.00" })
    .click();

  await expect(page.locator(".claim-head")).toContainText("Decided");
  await expect(decided.getByText("Paid $1,150.00")).toBeVisible();
  await expect(decided.getByText(/signed off by Dana Whitfield/)).toBeVisible();
});
