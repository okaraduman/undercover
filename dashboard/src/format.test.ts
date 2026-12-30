import { expect, it } from "vitest";
import { day, moment, money, words } from "./format";

it("formats money as US dollars", () => {
  expect(money(1250)).toBe("$1,250.00");
  expect(money(0)).toBe("$0.00");
});

it("formats a date without shifting it by time zone", () => {
  expect(day("2026-06-24")).toBe("Jun 24, 2026");
});

it("formats a moment with the time", () => {
  expect(moment("2026-12-30T16:00:05+00:00")).toMatch(
    /^Dec 30, \d{1,2}:00:05 [AP]M$/,
  );
});

it("turns identifiers into words", () => {
  expect(words("trip_delay")).toBe("Trip delay");
  expect(words("electronics_plus")).toBe("Electronics plus");
});
