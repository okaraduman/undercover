import {
  act,
  cleanup,
  fireEvent,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { Claim, DecisionKind } from "./api";
import { customer, handlers, policy, steps, waitingClaim } from "./fixtures";
import { renderAt, stubFetch, type Routes } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

const decidedAt = "2026-12-30T16:00:05+00:00";

function routesFor(claim: Claim, claimSteps = steps): Routes {
  return {
    [`/api/claims/${claim.claim_id}`]: claim,
    [`/api/claims/${claim.claim_id}/steps`]: claimSteps,
    "/api/policies/POL-2001": policy,
    "/api/customers/CUS-3001": customer,
    "/api/handlers": handlers,
  };
}

function decided(
  kind: DecisionKind,
  payout: number,
  overrides: Partial<Claim>,
): Claim {
  return {
    ...waitingClaim,
    status: "decided",
    decision: {
      decision: kind,
      payout,
      reasons: "The airline confirmed the delay.",
      policy_section: "3. Trip Delay",
      decided_at: decidedAt,
    },
    ...overrides,
  };
}

const awaitingSignOff = decided("approve", 1150, {
  claim_id: "CLM-1002",
  status: "awaiting_sign_off",
});

it("shows the claim in full, with its policy and claim history", async () => {
  stubFetch(routesFor(waitingClaim, []));
  renderAt("/claims/CLM-1001");
  expect(
    await screen.findByRole("heading", { name: "CLM-1001" }),
  ).toBeDefined();
  expect(
    screen.getByText("My flight home from Rome was canceled."),
  ).toBeDefined();
  expect(screen.getByText("Airport hotel, one night")).toBeDefined();
  expect(screen.getByText("$340.00")).toBeDefined();
  expect(screen.getByText("Meridian Air cancellation notice")).toBeDefined();
  expect(screen.getByText("Carrier report")).toBeDefined();
  expect(await screen.findByText("UnderCover Premium")).toBeDefined();
  expect(screen.getByText("Electronics Plus")).toBeDefined();
  expect(screen.getByText("$3,100.00")).toBeDefined();
  expect(await screen.findByText("CLM-0412")).toBeDefined();
  expect(
    screen.getByText("The agent hasn't worked this claim yet."),
  ).toBeDefined();
  expect(screen.getByText("No steps yet.")).toBeDefined();
});

it("shows the agent's steps as they arrive", async () => {
  vi.useFakeTimers();
  const inProgress: Claim = { ...waitingClaim, status: "in_progress" };
  const routes = routesFor(inProgress, []);
  stubFetch(routes);
  renderAt("/claims/CLM-1001");
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(screen.getByText("The agent is working on this claim.")).toBeDefined();
  expect(screen.getByText("No steps yet.")).toBeDefined();

  routes["/api/claims/CLM-1001/steps"] = steps;
  await act(() => vi.advanceTimersByTimeAsync(1000));
  const work = within(screen.getByRole("region", { name: "The agent's work" }));
  expect(work.getByText("Read the claim")).toBeDefined();
  expect(work.getByText('{"claim_id": "CLM-1001"}')).toBeDefined();
  expect(work.getByText("get_claim")).toBeDefined();
  expect(work.getByText(/"story": "My flight home/)).toBeDefined();
  expect(
    work.getByText("Approved and paid $420.00 under Section 3."),
  ).toBeDefined();
});

it("keeps showing steps that arrive after the decision", async () => {
  vi.useFakeTimers();
  const claim = decided("approve", 420, {});
  const routes = routesFor(claim, steps.slice(0, 2));
  stubFetch(routes);
  renderAt("/claims/CLM-1001");
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(screen.getByText("Read the claim")).toBeDefined();

  routes["/api/claims/CLM-1001/steps"] = steps;
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(
    screen.getByText("Approved and paid $420.00 under Section 3."),
  ).toBeDefined();
});

it("shows a refused payment in the steps", async () => {
  stubFetch(
    routesFor(awaitingSignOff, [
      {
        step_id: 9,
        kind: "tool_result",
        name: "pay_claim",
        content:
          "Refused (403): A payout over $1,000.00 needs a handler's sign-off.",
        created_at: decidedAt,
      },
    ]),
  );
  renderAt("/claims/CLM-1002");
  expect(await screen.findByText("Refused")).toBeDefined();
  expect(screen.getByText(/needs a handler's sign-off/)).toBeDefined();
});

it("signs off an approval over the limit, which pays it", async () => {
  const routes = routesFor(awaitingSignOff, []);
  const signedOff = {
    ...awaitingSignOff,
    status: "decided",
    sign_off: {
      handler_id: "HND-01",
      handler_name: "Dana Whitfield",
      signed_off_at: decidedAt,
    },
    payment: { amount: 1150, paid_at: decidedAt },
  };
  routes["POST /api/claims/CLM-1002/sign-off"] = signedOff;
  const fetch = stubFetch(routes);
  renderAt("/claims/CLM-1002");

  const button = await screen.findByRole("button", {
    name: "Sign off and pay $1,150.00",
  });
  expect(button.hasAttribute("disabled")).toBe(true);
  await screen.findByRole("option", { name: "Dana Whitfield" });
  fireEvent.change(screen.getByRole("combobox", { name: "Handler" }), {
    target: { value: "HND-01" },
  });
  routes["/api/claims/CLM-1002"] = signedOff;
  fireEvent.click(button);

  expect(await screen.findByText("Paid $1,150.00")).toBeDefined();
  expect(screen.getByText(/signed off by Dana Whitfield/)).toBeDefined();
  expect(fetch).toHaveBeenCalledWith(
    "/api/claims/CLM-1002/sign-off",
    expect.objectContaining({
      method: "POST",
      body: JSON.stringify({ handler_id: "HND-01" }),
    }),
  );
});

it("says when a sign-off doesn't go through", async () => {
  stubFetch(routesFor(awaitingSignOff, []));
  renderAt("/claims/CLM-1002");
  await screen.findByRole("option", { name: "Marcus Oyelaran" });
  fireEvent.change(screen.getByRole("combobox", { name: "Handler" }), {
    target: { value: "HND-02" },
  });
  fireEvent.click(screen.getByRole("button"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The sign-off didn't go through. Please try again.",
  );
});

it("shows an approval that's paid", async () => {
  stubFetch(
    routesFor(
      decided("approve", 420, { payment: { amount: 420, paid_at: decidedAt } }),
    ),
  );
  renderAt("/claims/CLM-1001");
  const decision = within(
    await screen.findByRole("region", { name: "Decision" }),
  );
  expect(decision.getByText("Approved")).toBeDefined();
  expect(decision.getByText("$420.00")).toBeDefined();
  expect(decision.getByText("The airline confirmed the delay.")).toBeDefined();
  expect(decision.getByText(/^3\. Trip Delay\. Decided by/)).toBeDefined();
  expect(decision.getByText("Paid $420.00")).toBeDefined();
});

it("shows an approval that isn't paid yet", async () => {
  stubFetch(routesFor(decided("approve", 420, {})));
  renderAt("/claims/CLM-1001");
  expect(await screen.findByText("Not paid yet.")).toBeDefined();
});

it.each([
  ["decline", "Declined"],
  ["refer", "Referred"],
] as const)("shows a %s with no payment", async (kind, label) => {
  stubFetch(routesFor(decided(kind, 0, {})));
  renderAt("/claims/CLM-1001");
  const decision = within(
    await screen.findByRole("region", { name: "Decision" }),
  );
  expect(decision.getByText(label)).toBeDefined();
  expect(decision.queryByText(/Paid|Not paid/)).toBeNull();
});

it("shows a customer with no earlier claims and a policy with no add-ons", async () => {
  const routes = routesFor(waitingClaim, []);
  routes["/api/customers/CUS-3001"] = { ...customer, previous_claims: [] };
  routes["/api/policies/POL-2001"] = { ...policy, add_ons: [] };
  stubFetch(routes);
  renderAt("/claims/CLM-1001");
  expect(await screen.findByText("No earlier claims.")).toBeDefined();
  expect(await screen.findByText("None")).toBeDefined();
});

it("says when a claim can't be loaded", async () => {
  stubFetch({});
  renderAt("/claims/CLM-9999");
  expect((await screen.findByRole("alert")).textContent).toBe(
    "Claim CLM-9999 couldn't be loaded.",
  );
});
