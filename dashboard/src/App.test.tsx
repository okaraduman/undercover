import { act, cleanup, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { instructions, queue } from "./fixtures";
import { renderAt, stubFetch } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

it("shows the queue with each claim's state, decision and payout", async () => {
  stubFetch({ "/api/claims": queue });
  renderAt("/");
  expect(
    await screen.findByRole("heading", { name: "Claims queue" }),
  ).toBeDefined();
  const rows = await screen.findAllByRole("row");
  expect(rows).toHaveLength(5);
  const second = within(rows[2]);
  expect(
    second.getByRole("link", { name: "CLM-1002" }).getAttribute("href"),
  ).toBe("/claims/CLM-1002");
  expect(second.getByText("Daniel Okafor")).toBeDefined();
  expect(second.getByText("Baggage")).toBeDefined();
  expect(second.getAllByText("$1,150.00")).toHaveLength(2);
  expect(second.getByText("Waiting for sign-off")).toBeDefined();
  expect(second.getByText("Approved")).toBeDefined();
  expect(second.getByText("Jul 20, 2026")).toBeDefined();
});

it("counts the claims in each state", async () => {
  stubFetch({
    "/api/claims": [...queue, { ...queue[3], claim_id: "CLM-1005" }],
  });
  renderAt("/");
  expect((await screen.findByTestId("count-waiting")).textContent).toBe("2");
  expect(screen.getByTestId("count-in_progress").textContent).toBe("1");
  expect(screen.getByTestId("count-awaiting_sign_off").textContent).toBe("1");
  expect(screen.getByTestId("count-decided").textContent).toBe("1");
});

it("refreshes the queue every two seconds", async () => {
  vi.useFakeTimers();
  const fetch = stubFetch({ "/api/claims": queue });
  renderAt("/");
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(screen.getByTestId("count-waiting").textContent).toBe("1");
  fetch.mockResolvedValue(
    Response.json(queue.map((claim) => ({ ...claim, status: "decided" }))),
  );
  await act(() => vi.advanceTimersByTimeAsync(2000));
  expect(screen.getByTestId("count-waiting").textContent).toBe("0");
  expect(screen.getByTestId("count-decided").textContent).toBe("4");
});

it("says when the backend is down", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  renderAt("/");
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The backend isn't responding. Start it with npm run dev.",
  );
});

it("shows the agent's instructions, read only", async () => {
  stubFetch({ "/api/instructions": instructions });
  renderAt("/instructions");
  expect(await screen.findByText(/You are the UnderCover Agent/)).toBeDefined();
  expect(screen.getByText(/Policy Wording/)).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
});

it("says when the instructions can't be loaded", async () => {
  stubFetch({});
  renderAt("/instructions");
  expect(await screen.findByRole("alert")).toBeDefined();
});

it("links to the queue and the instructions", () => {
  stubFetch({ "/api/claims": queue });
  renderAt("/");
  const nav = screen.getByRole("navigation", { name: "Main" });
  expect(within(nav).getByRole("link", { name: "Queue" }).className).toBe(
    "active",
  );
  expect(
    within(nav).getByRole("link", { name: "Instructions" }).className,
  ).toBe("");
});

it("says when a page doesn't exist", () => {
  renderAt("/nowhere");
  expect(screen.getByRole("heading", { name: "Page not found" })).toBeDefined();
});
