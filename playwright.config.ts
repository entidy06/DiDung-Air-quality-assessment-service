import { defineConfig, devices } from "@playwright/test";
import { ADMIN_KEY, APP_URL, CRON_SECRET, SUPABASE_KEY, SUPABASE_URL } from "./tests/fixtures/supabase";

export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.e2e.ts",
  forbidOnly: !!process.env.CI,
  workers: 1,
  use: { ...devices["Desktop Chrome"], baseURL: APP_URL, trace: "retain-on-failure" },
  webServer: [
    {
      command: "node tests/fixtures/serve-supabase.mjs",
      url: SUPABASE_URL + "/health",
      reuseExistingServer: false,
    },
    {
      command: (process.env.PLAYWRIGHT_APP_BUILT === "1" ? "" : "npm run build && ") +
        "npm run start -- --hostname localhost --port 4331",
      url: APP_URL + "/auth",
      reuseExistingServer: false,
      timeout: 120_000,
      env: {
        NEXT_PUBLIC_SUPABASE_URL: SUPABASE_URL,
        NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: SUPABASE_KEY,
        NEXT_PUBLIC_MAPBOX_TOKEN: "",
        SUPABASE_SECRET_KEY: ADMIN_KEY,
        CRON_SECRET,
        NEXT_TELEMETRY_DISABLED: "1",
      },
    },
  ],
});
