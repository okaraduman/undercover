import { defineConfig } from "@playwright/test";

// The tests get their own freshly seeded backend and dashboard, apart from npm run dev.
// They share one database, so they run one at a time and each works on its own claim.
export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  workers: 1,
  use: { baseURL: "http://localhost:5174" },
  webServer: [
    {
      command:
        "uv run -m backend.seed && uv run -m uvicorn backend.main:app --port 8010",
      url: "http://127.0.0.1:8010/api/health",
      env: { UNDERCOVER_DB: "e2e/undercover.db" },
      reuseExistingServer: false,
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort",
      url: "http://localhost:5174",
      env: { BACKEND_URL: "http://127.0.0.1:8010" },
      reuseExistingServer: false,
    },
  ],
});
