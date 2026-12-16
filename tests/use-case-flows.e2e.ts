import { expect, test } from "@playwright/test";
import { chooseLocation, enterCredentials, isolateBrowser, login, waitForDashboard } from "./fixtures/browser";
import { APP_URL, L1, L2, L3, PASSWORD, users } from "./fixtures/supabase";

test.beforeEach(({ context }) => isolateBrowser(context));

test("TC-15-01 public landing explains the service and access to live data", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Ngoài kia");
  await expect(page.getByText("AQI & PM2.5 theo khu vực", { exact: true })).toBeVisible();
  await expect(page.getByText("Thời tiết & lời khuyên", { exact: true })).toBeVisible();
  await expect(page.getByText("Lịch sử & dự báo", { exact: true })).toBeVisible();
  await expect(page.getByText("Ngưỡng riêng & thông báo", { exact: true })).toBeVisible();
  await expect(page.getByText("Đăng nhập để chọn khu vực và xem dữ liệu mô hình.")).toBeVisible();
  await expect(page.getByRole("banner").getByRole("link", { name: "Đăng nhập" })).toHaveAttribute("href", "/auth");
});

test("TC-15-02 demo changes values and period without requesting live data or writing preferences", async ({ page }) => {
  const apiRequests: string[] = [];
  page.on("request", request => {
    if (new URL(request.url()).pathname.startsWith("/api/")) apiRequests.push(request.url());
  });
  await page.goto("/");
  const scenario = page.getByRole("group", { name: "Đổi tình huống minh họa" });
  for (const { name, aqi, pm } of [
    { name: "Xấu", aqi: "176", pm: "105 µg/m³" },
    { name: "Tốt", aqi: "42", pm: "10 µg/m³" },
    { name: "Thiếu dữ liệu", aqi: "—", pm: "Chưa có dữ liệu" },
  ]) {
    const button = scenario.getByRole("button", { name, exact: true });
    await button.click();
    await expect(button).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("#aqi-number")).toHaveText(aqi);
    await expect(page.locator("#pm-value")).toHaveText(pm);
  }
  const periods = page.getByRole("group", { name: "Khoảng thời gian biểu đồ minh họa" });
  await periods.getByRole("button", { name: "24 giờ qua" }).click();
  await expect(page.locator("#chart-type")).toHaveText("LỊCH SỬ MINH HỌA");
  await periods.getByRole("button", { name: "24 giờ tới" }).click();
  await expect(page.locator("#chart-type")).toHaveText("DỰ BÁO MINH HỌA");
  await expect(page).toHaveURL(APP_URL + "/");
  expect(apiRequests).toEqual([]);
});

test("TC-15-03 landing links to sign-in and then to the registration form", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("banner").getByRole("link", { name: "Đăng nhập" }).click();
  await expect(page).toHaveURL(APP_URL + "/auth");
  await expect(page.getByRole("heading", { name: "Đăng nhập" })).toBeVisible();
  await page.getByRole("button", { name: "Tạo tài khoản" }).click();
  await expect(page.getByRole("heading", { name: "Tạo tài khoản" })).toBeVisible();
  await expect(page.getByLabel("Mật khẩu")).toHaveAttribute("autocomplete", "new-password");
});

test("TC-15-04 / TC-01-04 protected dashboard redirects a guest to auth", async ({ page }) => {
  await page.goto("/app");
  await expect(page).toHaveURL(APP_URL + "/auth?next=/app");
  await expect(page.getByRole("heading", { name: "Điều kiện hôm nay" })).toHaveCount(0);
});

for (const { user, target } of [
  { user: "A", target: "/app" },
  { user: "ADM", target: "/admin" },
] as const) {
  test(`TC-04-01 / TC-15-04 recognized ${user} session reaches ${target}`, async ({ page }) => {
    await login(page, user);
    await page.goto("/");
    await expect(page).toHaveURL(APP_URL + target);
    await page.goto("/auth");
    await expect(page).toHaveURL(APP_URL + target);
    if (user === "A") {
      await waitForDashboard(page);
      await expect(page.getByText(users.A.email, { exact: true })).toBeVisible();
      await expect(page.getByText(users.B.email, { exact: true })).toHaveCount(0);
    }
  });
}

test("TC-15-04 expired session with failed refresh sees the public landing", async ({ page, context }) => {
  await login(page);
  const authCookie = (await context.cookies(APP_URL)).find(cookie => /^sb-.*-auth-token$/.test(cookie.name));
  expect(authCookie).toBeDefined();
  const cookie = authCookie!;
  const prefix = "base64-";
  expect(cookie.value.startsWith(prefix)).toBe(true);
  const session = JSON.parse(Buffer.from(cookie.value.slice(prefix.length), "base64url").toString("utf8"));
  session.expires_at = 1;
  await context.addCookies([{ ...cookie, value: prefix + Buffer.from(JSON.stringify(session)).toString("base64url") }]);
  await page.goto("/");
  await expect(page).toHaveURL(APP_URL + "/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Ngoài kia");
});

for (const { next, target } of [
  { next: "/app?origin=test", target: "/app?origin=test" },
  { next: "/admin", target: "/app" },
  { next: "https://example.test", target: "/app" },
]) {
  test(`TC-04-06 login with next=${next} lands at ${target}`, async ({ page }) => {
    await login(page, "A", "/auth?next=" + encodeURIComponent(next));
    await expect(page).toHaveURL(APP_URL + target);
  });
}

test("TC-04-02 invalid email and wrong password do not open protected data", async ({ page }) => {
  await page.goto("/auth");
  await page.getByLabel("Email").fill("invalid-email");
  await page.getByLabel("Mật khẩu").fill(PASSWORD);
  const submit = page.getByRole("button", { name: "Đăng nhập", exact: true });
  await submit.click();
  expect(await page.getByLabel("Email").evaluate((input: HTMLInputElement) => input.validity.typeMismatch)).toBe(true);
  await enterCredentials(page, "A", "wrong-password");
  await submit.click();
  await expect(page.getByRole("region", { name: "Đăng nhập" }).getByRole("alert")).toContainText("Thông tin đăng nhập không hợp lệ");
  await page.goto("/app");
  await expect(page).toHaveURL(APP_URL + "/auth?next=/app");
});

test("TC-04-03 registration requiring confirmation displays instructions and stays signed out", async ({ page }) => {
  await page.goto("/auth");
  await page.getByRole("button", { name: "Tạo tài khoản" }).click();
  await enterCredentials(page, "NEW");
  await page.getByRole("region", { name: "Tạo tài khoản" }).locator("form").getByRole("button", { name: "Tạo tài khoản" }).click();
  await expect(page.getByRole("status")).toHaveText(/Kiểm tra email để xác nhận tài khoản/);
  await page.goto("/app");
  await expect(page).toHaveURL(APP_URL + "/auth?next=/app");
});

test("TC-04-04 Google callback establishes a usable session with the provider fixture", async ({ page }) => {
  await page.goto("/auth");
  await page.getByRole("button", { name: "Tiếp tục với Google" }).click();
  await expect(page).toHaveURL(APP_URL + "/app");
  await page.reload();
  await waitForDashboard(page);
});

for (const { label, path } of [
  { label: "denied consent", path: "/auth/callback?error=access_denied" },
  { label: "missing code", path: "/auth/callback" },
  { label: "invalid code", path: "/auth/callback?code=fixture-invalid" },
]) {
  test(`TC-04-05 ${label} returns to auth safely`, async ({ page }) => {
    await page.goto(path);
    await expect(page).toHaveURL(/\/auth\?auth_error=1/);
    await expect(page.getByRole("region", { name: "Đăng nhập" }).getByRole("alert")).toBeVisible();
    await page.goto("/app");
    await expect(page).toHaveURL(APP_URL + "/auth?next=/app");
  });
}

test("TC-01-01 / TC-09-01 renders current AQ and provenance from the selected location", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  await chooseLocation(page.getByLabel("Khu vực đang xem"), L1);
  const air = page.getByRole("region", { name: "Chất lượng không khí" });
  await expect(air.getByText("62", { exact: true })).toBeVisible();
  await expect(air).toContainText(/PM2\.5 18,4 µg\/m³ · open-meteo · Dữ liệu mô hình · hiệu lực .+UTC\+7/);
  await expect(page.getByText("Dữ liệu để tham khảo tại Bến Nghé")).toBeVisible();
});

test("TC-01-02 a delayed response for L1 cannot replace the selected L2", async ({ page }) => {
  const firstRequest = Promise.withResolvers<void>();
  const release = Promise.withResolvers<void>();
  const delivered = Promise.withResolvers<void>();
  const validAt = "2026-12-03T02:00:00.000Z";
  await page.route("**/api/air-quality/current?*", async route => {
    const locationId = new URL(route.request().url()).searchParams.get("locationId");
    const isL1 = locationId === L1;
    if (isL1) {
      firstRequest.resolve();
      await release.promise;
    }
    try {
      await route.fulfill({ json: {
        us_aqi: isL1 ? 62 : 122, pm2_5: isL1 ? 18.4 : 31, source: "open-meteo",
        data_type: "modeled", valid_at: validAt, fetched_at: validAt,
      } });
    } finally {
      if (isL1) delivered.resolve();
    }
  });
  try {
    await login(page);
    await waitForDashboard(page);
    const area = page.getByLabel("Khu vực đang xem");
    await chooseLocation(area, L1);
    await firstRequest.promise;
    await chooseLocation(area, L2);
    const air = page.getByRole("region", { name: "Chất lượng không khí" });
    await expect(air.getByText("122", { exact: true })).toBeVisible();
    release.resolve();
    await delivered.promise;
    await expect(air.getByText("122", { exact: true })).toBeVisible();
    await expect(air.getByText("62", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Dữ liệu để tham khảo tại Thủ Đức")).toBeVisible();
  } finally {
    release.resolve();
  }
});

test("TC-02-03 / TC-10-02 empty forecast and history show no curve", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  await chooseLocation(page.getByLabel("Khu vực đang xem"), L3);
  await expect(page.getByRole("region", { name: "Chất lượng không khí" })).toContainText("Chưa có dữ liệu cho khu vực này.");
  const chart = page.getByRole("region", { name: "AQI theo giờ" });
  for (const { label, endpoint } of [{ label: "Lịch sử", endpoint: "history" }, { label: "Dự báo", endpoint: "forecast" }]) {
    const loaded = page.waitForResponse(response => {
      const url = new URL(response.url());
      return url.pathname.endsWith("/" + endpoint) && url.searchParams.get("locationId") === L3;
    });
    await chart.getByRole("button", { name: label }).click();
    expect((await loaded).status()).toBe(200);
    await expect(chart).toContainText("Chưa có mốc AQI trong khoảng thời gian này.");
    await expect(chart.getByRole("img")).toHaveCount(0);
  }
});

test("TC-02-03 forecast with only null values does not render a curve", async ({ page }) => {
  await page.route("**/api/air-quality/forecast?*", route => route.fulfill({ json: {
    data_type: "modeled",
    items: [{ valid_at: "2026-12-03T04:00:00.000Z", us_aqi: null, pm2_5: null }],
  } }));
  await login(page);
  await waitForDashboard(page);
  const chart = page.getByRole("region", { name: "AQI theo giờ" });
  await expect(chart).toContainText("Chưa có mốc AQI trong khoảng thời gian này.");
  await expect(chart.getByRole("img")).toHaveCount(0);
});

for (const { status, message } of [
  { status: 400, message: "Fixture read error" },
  { status: 500, message: "Không xử lý được yêu cầu" },
  { status: "timedout", message: "Không kết nối được máy chủ" },
  { status: 401, message: "Phiên đăng nhập đã hết hạn" },
] as const) {
  test(`TC-10-03 environmental cards show ${status} without replacement readings`, async ({ page }) => {
    await page.route(/\/api\/(?:air-quality\/(?:current|forecast|history)|map\/snapshot)(?:\?|$)/, route =>
      status === "timedout" ? route.abort(status) : route.fulfill({ status, json: { error: "Fixture read error" } }),
    );
    await login(page);
    await waitForDashboard(page);
    const air = page.getByRole("region", { name: "Chất lượng không khí" });
    const chart = page.getByRole("region", { name: "AQI theo giờ" });
    const map = page.getByRole("region", { name: "Bản đồ khu vực" });
    await expect(air.getByRole("alert")).toContainText(message);
    await expect(air.getByText("US AQI · ước tính mô hình")).toHaveCount(0);
    await expect(map.getByRole("alert")).toContainText(message);
    for (const period of ["Dự báo", "Lịch sử"]) {
      await chart.getByRole("button", { name: period }).click();
      await expect(chart.getByRole("alert")).toContainText(message);
      await expect(chart.getByRole("img")).toHaveCount(0);
    }
  });
}

test("TC-06-01 saves a threshold in the dashboard and restores it after reload", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  await chooseLocation(page.getByLabel("Khu vực đang xem"), L1);
  const preferences = page.getByRole("region", { name: "Ngưỡng của tôi" });
  await preferences.getByLabel("Ngưỡng", { exact: true }).fill("100");
  const saved = page.waitForResponse(response => response.url().endsWith("/api/me/thresholds") && response.request().method() === "POST");
  await preferences.getByRole("button", { name: "Thêm ngưỡng" }).click();
  expect((await saved).status()).toBe(201);
  const item = preferences.getByRole("listitem").filter({ hasText: "Bến Nghé" });
  await expect(item).toContainText("100");
  await page.reload();
  await waitForDashboard(page);
  await expect(item).toContainText("100");
});

for (const width of [390, 1440]) {
  test(`TC-NFR-02 no horizontal page overflow at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 850 });
    const expectFits = async () => expect.poll(() => page.evaluate(() =>
      document.documentElement.scrollWidth - document.documentElement.clientWidth,
    )).toBeLessThanOrEqual(0);
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expectFits();
    await page.goto("/auth");
    await expect(page.getByRole("heading", { name: "Đăng nhập" })).toBeVisible();
    await expectFits();
    await login(page);
    await waitForDashboard(page);
    await expectFits();
  });
}

test("TC-03-04 map without a token leaves the supplied history available", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  const map = page.getByRole("region", { name: "Bản đồ khu vực" });
  await expect(map.getByText(/Chưa cấu hình token Mapbox/)).toBeVisible();
  const chart = page.getByRole("region", { name: "AQI theo giờ" });
  await chart.getByRole("button", { name: "Lịch sử" }).click();
  await expect(chart.getByRole("img", { name: /Xu hướng US AQI/ })).toBeVisible();
  await expect(chart.getByText(/Dữ liệu mô hình/)).toBeVisible();
});

for (const variant of [
  { id: "TC-10-01", label: "at three hours", ageSeconds: 10_800, stale: false },
  { id: "TC-10-01", label: "older than three hours", ageSeconds: 10_801, stale: true },
  { id: "TC-10-05", label: "missing valid time", ageSeconds: null, stale: false },
]) {
  test(`${variant.id} displays truthful AQ time when ${variant.label}`, async ({ page }) => {
    const now = Math.floor(Date.now() / 60_000) * 60_000;
    const validity = variant.ageSeconds === null ? null : now - variant.ageSeconds * 1000;
    const fetched = now - 5 * 60_000;
    const vietnamTime = (time: number) => new Date(time + 7 * 3_600_000).toISOString().slice(11, 16);
    await page.clock.setFixedTime(new Date(now));
    await page.route("**/api/air-quality/current?*", route => route.fulfill({ json: {
      us_aqi: 62, pm2_5: 18.4, source: "open-meteo", data_type: "modeled",
      valid_at: validity === null ? null : new Date(validity).toISOString(), fetched_at: new Date(fetched).toISOString(),
    } }));
    await login(page);
    await waitForDashboard(page);
    const air = page.getByRole("region", { name: "Chất lượng không khí" });
    await expect(air).toContainText(validity === null ? "Chưa có thời điểm dữ liệu" : vietnamTime(validity));
    await expect(air.getByText(/Dữ liệu cũ/)).toHaveCount(variant.stale ? 1 : 0);
    await expect(air.getByText(vietnamTime(fetched), { exact: false })).toHaveCount(0);
  });
}
