import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { vi } from "vitest";
import { App } from "./App";

export type Routes = Record<string, unknown>;

/** Stub fetch with a JSON reply for each path; other paths get a 404. */
export function stubFetch(routes: Routes) {
  const fetch = vi.fn((path: string, init?: RequestInit) => {
    const key = init?.method === "POST" ? `POST ${path}` : path;
    return Promise.resolve(
      key in routes
        ? Response.json(routes[key])
        : Response.json({ detail: "Not found" }, { status: 404 }),
    );
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

export function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}
