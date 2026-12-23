import { expect, test } from "@playwright/test";
import { chooseLocation, enterCredentials, isolateBrowser, login, waitForDashboard } from "./fixtures/browser";
import { APP_URL, L1, L2, L3, locations, PASSWORD, users } from "./fixtures/supabase";
import { period } from "../src/lib/flood/assessment";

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
    const bell = page.getByRole("button", { name: /^Thông báo/ });
    await expect(bell).toBeVisible();
    if (user === "A") {
      await waitForDashboard(page);
      const sidebar = page.getByRole("complementary");
      await expect(sidebar.getByText("alice", { exact: true })).toBeVisible();
      await expect(sidebar).not.toContainText("@example.test");
      await page.goto("/admin");
      await expect(page).toHaveURL(APP_URL + "/forbidden");
      await expect(bell).toBeVisible();
    }
    await bell.click();
    await expect(page.getByRole("region", { name: "Thông báo" })).toBeInViewport({ ratio: 0.99 });
  });
}

test("Sidebar saves an email username once and isolates the next account", async ({ page }) => {
  const sidebar = page.getByRole("complementary");
  const writes: string[] = [];
  page.on("request", request => {
    if (request.url() === APP_URL + "/api/me" && request.method() === "PATCH") writes.push(request.postDataJSON().initializeFor);
  });
  const saved = page.waitForResponse(r => r.url() === APP_URL + "/api/me" && r.request().method() === "PATCH");
  await login(page, "C");
  expect((await saved).status()).toBe(204);
  await page.reload();
  await expect(sidebar.getByText("charlie", { exact: true })).toBeVisible();
  await expect(sidebar.getByText("C", { exact: true })).toBeVisible();
  expect(await (await page.request.get("/api/me")).json()).toMatchObject({ id: users.C.id, display_name: "charlie" });
  await sidebar.getByRole("button", { name: "Đăng xuất" }).click();
  await expect(page).toHaveURL(APP_URL + "/");
  await page.route("https://lh3.googleusercontent.com/avatar", route => route.fulfill({
    contentType: "image/svg+xml", body: '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><circle cx="20" cy="20" r="20"/></svg>',
  }));
  await login(page, "B");
  await expect(sidebar).toContainText("Bình Nguyễn");
  await expect(sidebar).not.toContainText("charlie");
  await expect.poll(() => sidebar.locator("img").evaluate(img => (img as HTMLImageElement).naturalWidth)).toBe(40);
  expect(writes).toEqual([users.C.id]);
  expect((await page.request.patch("/api/me", { data: { initializeFor: users.C.id } })).status()).toBe(400);
  expect((await page.request.patch("/api/me", { data: { initializeFor: users.B.id } })).status()).toBe(204);
  expect(await (await page.request.get("/api/me")).json()).toMatchObject({ display_name: "Bình Nguyễn Văn Hoàng Minh Khánh" });
});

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
  await expect(air.getByText("PM2.5 18,4 µg/m³", { exact: true })).toBeVisible();
  await expect(air.getByText("US AQI", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Open-Meteo" })).toHaveAttribute("href", "https://open-meteo.com/");
  await expect(page.getByRole("link", { name: "CAMS" })).toHaveAttribute("href", "https://atmosphere.copernicus.eu/");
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
  const chart = page.getByRole("region", { name: "PM2.5 theo giờ" });
  for (const { label, endpoint } of [{ label: "Lịch sử", endpoint: "history" }, { label: "Dự báo", endpoint: "forecast" }]) {
    const loaded = page.waitForResponse(response => {
      const url = new URL(response.url());
      return url.pathname.endsWith("/" + endpoint) && url.searchParams.get("locationId") === L3;
    });
    await chart.getByRole("button", { name: label }).click();
    expect((await loaded).status()).toBe(200);
    await expect(chart).toContainText("Chưa có mốc PM2.5 trong khoảng thời gian này.");
    await expect(chart.getByRole("img")).toHaveCount(0);
  }
});

test("TC-02-03 forecast with only null values does not render a curve", async ({ page }) => {
  await page.route("**/api/air-quality/forecast?*", route => route.fulfill({ json: {
    data_type: "modeled",
    issue_time: "2026-12-03T01:00:00Z",
    items: [{ valid_at: "2026-12-03T04:00:00.000Z", us_aqi: null, pm2_5: null }],
  } }));
  await login(page);
  await waitForDashboard(page);
  const chart = page.getByRole("region", { name: "PM2.5 theo giờ" });
  await expect(chart).toContainText("Chưa có mốc PM2.5 trong khoảng thời gian này.");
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
    const chart = page.getByRole("region", { name: "PM2.5 theo giờ" });
    const map = page.getByRole("region", { name: "Bản đồ khu vực" });
    await expect(air.getByRole("alert")).toContainText(message);
    await expect(air.getByText("US AQI", { exact: true })).toHaveCount(0);
    for (const period of ["Dự báo", "Lịch sử"]) {
      await chart.getByRole("button", { name: period }).click();
      await expect(chart.getByRole("alert")).toContainText(message);
      await expect(chart.getByRole("img")).toHaveCount(0);
    }
    await page.getByRole("link", { name: "Bản đồ" }).click();
    await expect(map.getByRole("alert")).toContainText(message);
  });
}

test("TC-06-01 saves a threshold in the dashboard and restores it after reload", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  await chooseLocation(page.getByLabel("Khu vực đang xem"), L1);
  await page.getByRole("link", { name: "Ngưỡng của tôi" }).click();
  const preferences = page.getByRole("region", { name: "Ngưỡng của tôi" });
  await preferences.getByLabel("Ngưỡng", { exact: true }).fill("100");
  const saved = page.waitForResponse(response => response.url().endsWith("/api/me/thresholds") && response.request().method() === "POST");
  await preferences.getByRole("button", { name: "Thêm ngưỡng" }).click();
  expect((await saved).status()).toBe(201);
  const item = preferences.getByRole("listitem").filter({ hasText: "Bến Nghé" });
  await expect(item).toContainText("100");
  await page.reload();
  await expect(item).toContainText("100");
});

test("Dashboard restores legacy links, sign-in destinations and browser history", async ({ page }) => {
  await page.goto("/app/notifications");
  await expect(page).toHaveURL(APP_URL + "/auth?next=/app/notifications");
  await enterCredentials(page, "A");
  await page.getByRole("button", { name: "Đăng nhập", exact: true }).click();
  const current = page.locator('nav [aria-current="page"]');
  const panel = page.getByRole("region", { name: "Thông báo" });
  await expect(panel).toBeVisible();
  await expect(current).toHaveText("Tổng quan");
  await expect(panel).toBeInViewport({ ratio: 0.99 });
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await page.getByRole("link", { name: "Bản đồ" }).click();
  await expect(current).toHaveText("Bản đồ");
  await page.goBack();
  await expect(current).toHaveText("Tổng quan");
  await page.goForward();
  await expect(current).toHaveText("Bản đồ");
  await page.goto("/app#app-notifications");
  await expect(panel).toBeVisible();
  await expect(page).toHaveURL(APP_URL + "/app");
  await expect(current).toHaveText("Tổng quan");
  await page.getByRole("button", { name: "Đăng xuất" }).click();
  await expect(page).toHaveURL(APP_URL + "/");
  await page.goto("/app#app-map");
  await enterCredentials(page, "A");
  await page.getByRole("button", { name: "Đăng nhập", exact: true }).click();
  await expect(page).toHaveURL(APP_URL + "/app/map");
});

test("Notification bell retains history across pages, handles failures and only announces new items", async ({ page }) => {
  await page.clock.install();
  let latest = 103;
  let offline = true;
  await page.route("**/api/me/notifications*", route => {
    const params = new URL(route.request().url()).searchParams;
    if (offline) return route.abort();
    const start = Number(params.get("beforeId") ?? latest + 1) - 1;
    const items = Array.from({ length: Math.min(50, start) }, (_, index) => ({
      id: start - index, title: `Tin ${start - index}`, body: "PM2.5 vượt ngưỡng", is_read: false, created_at: "2026-12-22T12:00:00.012345+00:00",
    }));
    return route.fulfill({ json: { items, unread_count: latest } });
  });
  await login(page);
  await waitForDashboard(page);
  const bell = page.getByRole("button", { name: /^Thông báo/ });
  const panel = page.getByRole("region", { name: "Thông báo" });
  const toast = page.locator(".inbox-toast");
  await bell.click();
  await expect(panel.getByRole("alert")).toBeVisible();
  offline = false;
  await panel.getByText("Thử lại").click();
  await expect(bell).toHaveText("99+");
  await expect(panel).toContainText("103 chưa đọc");
  await expect(toast).toHaveCount(0);
  await expect(panel.getByRole("article")).toHaveCount(50);
  const more = panel.getByRole("button", { name: "Xem thêm" });
  await more.click();
  await expect(panel.getByRole("article")).toHaveCount(100);
  expect(await panel.locator(".inbox-list").evaluate(list => list.scrollTop)).toBeGreaterThan(0);
  await more.click();
  await expect(panel.getByRole("article")).toHaveCount(103);
  await expect(more).toHaveCount(0);
  await page.keyboard.press("Escape");
  await page.getByRole("link", { name: "Bản đồ" }).click();
  await expect(page).toHaveURL(APP_URL + "/app/map");
  latest++;
  await page.clock.fastForward(30_000);
  await expect(toast).toContainText("Tin 104");
  await toast.getByText("Xem thông báo").click();
  await expect(panel.getByRole("article")).toHaveCount(104);
  await expect(panel.locator("article strong")).toHaveText(Array.from({ length: 104 }, (_, i) => `Tin ${104 - i}`));
  await page.getByRole("heading", { level: 1 }).click();
  await expect(panel).toBeHidden();
  await page.clock.fastForward(30_000);
  await expect(toast).toHaveCount(0);
  latest++;
  await page.clock.fastForward(30_000);
  await expect(toast).toContainText("Tin 105");
  await page.clock.fastForward(7_000);
  await expect(toast).toHaveCount(0);
  await page.getByRole("button", { name: "Đăng xuất" }).click();
  await expect(page).toHaveURL(APP_URL + "/");
  await expect(bell).toHaveCount(0);
  latest = 0;
  await login(page, "B");
  await bell.click();
  await expect(panel).toContainText("Bạn chưa có thông báo nào.");
  await expect(panel.getByRole("article")).toHaveCount(0);
});

for (const width of [320, 390, 728, 1440]) {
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
    await page.route("**/api/weather/current?*", route => route.fulfill({ json: {
      precipitation_probability: 2, relative_humidity: 74, wind_speed: 3.3, precipitation: 0,
      source: "open-meteo", valid_at: "2026-12-22T13:00:00Z", fetched_at: "2026-12-22T12:59:00Z",
    } }));
    await login(page, "B");
    await waitForDashboard(page);
    const sidebar = page.getByRole("complementary");
    await expect(sidebar).toContainText("Bình Nguyễn Văn Hoàng Minh Khánh");
    await expect(sidebar.locator("img")).toHaveAttribute("hidden", "");
    await expect(sidebar.getByText("B", { exact: true })).toBeVisible();
    await expect(sidebar.getByRole("link", { name: "Thông báo" })).toHaveCount(0);
    for (const [name, path] of [["Tổng quan", "/app"], ["Ngưỡng của tôi", "/app/thresholds"], ["Khu vực đã lưu", "/app/saved-locations"], ["Bản đồ", "/app/map"]]) {
      if (path !== "/app") await sidebar.getByRole("link", { name }).click();
      await expect(page).toHaveURL(APP_URL + path);
      const active = sidebar.locator('nav [aria-current="page"]');
      await expect(active).toHaveText([name]);
      await expect(active).toBeInViewport();
      await expect(page.locator(".exp-app-content .exp-card")).toHaveCount(path === "/app" ? 4 : 1);
      const bell = page.getByRole("button", { name: /^Thông báo/ });
      await expect(bell).toBeInViewport();
      await bell.press("Enter");
      const panel = page.getByRole("region", { name: "Thông báo" });
      await expect(panel).toBeInViewport({ ratio: 0.99 });
      await expect(panel.getByText("Bạn chưa có thông báo nào.")).toBeVisible();
      expect(await panel.evaluate(element => {
        const trigger = element.previousElementSibling!.getBoundingClientRect();
        const box = element.getBoundingClientRect();
        return box.top - trigger.bottom;
      })).toBeCloseTo(12, 0);
      await page.keyboard.press("Escape");
      await expect(panel).toBeHidden();
      if (path === "/app") {
        await expect(page.locator(".exp-weather-stats b")).toHaveText(["2%", "74%", "3,3 km/h", "0 mm"]);
        await page.setViewportSize({ width, height: 540 });
        expect(await bell.evaluate(button => {
          window.scrollTo({ top: 0, behavior: "instant" });
          const top = button.getBoundingClientRect().top;
          window.scrollTo({ top: 120, behavior: "instant" });
          const distance = top - button.getBoundingClientRect().top;
          const scrolled = window.scrollY;
          window.scrollTo({ top: 0, behavior: "instant" });
          return scrolled > 0 && Math.abs(distance - scrolled) < 1;
        })).toBe(true);
        await page.setViewportSize({ width, height: 850 });
      }
      if (path === "/app" && width > 700) {
        expect(await page.locator(".exp-app-grid").evaluate(grid => {
          const [air, trend, weather, advice] = Array.from(grid.querySelectorAll("section"), el => el.getBoundingClientRect());
          return [trend.top - air.bottom, advice.top - weather.bottom, weather.left - air.right,
            trend.width === air.width, weather.width === advice.width, Math.abs(air.width - (grid.clientWidth - 24) * 0.59) < 1];
        })).toEqual([24, 24, 24, true, true, true]);
      }
      await expectFits();
    }
    await expect.poll(() => page.evaluate(() => {
      const menu = document.querySelector("aside")!.getBoundingClientRect();
      const map = document.getElementById("app-map")!.getBoundingClientRect();
      return menu.top === 0 && map.top >= (map.left < menu.right ? menu.bottom : 0) && map.top < innerHeight;
    })).toBe(true);
    await expect(sidebar.getByRole("button", { name: "Đăng xuất" })).toBeInViewport();
    await expectFits();
  });
}

test("Flood V7 uses the selected area and separates demo from real forecasts", async ({ page }) => {
  const mode = process.env.FLOOD_E2E;
  test.skip(!mode || mode === "off", "Run with FLOOD_E2E=demo, live or local");
  const requests: URL[] = [];
  let unavailable = false;
  await page.route("https://api.mapbox.com/styles/v1/**", route => route.fulfill({
    json: { version: 8, sources: {}, layers: [{ id: "base", type: "background" }] },
  }));
  await page.route("**/api/map/flood?*", route => {
    const url = new URL(route.request().url());
    requests.push(url);
    const window = url.searchParams.get("window") === "next" ? "next" : "current";
    if (unavailable) return route.fulfill({ body: "null", contentType: "application/json" });
    const { start, decision } = period(Date.now(), window);
    const values = window === "next" ? [0.00001, 0.999999, null] : [0.011708, 0.00086, null];
    const items = locations.filter(item => item.is_active).map(({ id, name, longitude, latitude }, i) =>
      ({ id, name, longitude, latitude, rawEstimate: values[i] }));
    return route.fulfill({ json: { start, decision, items } });
  });
  await login(page);
  await waitForDashboard(page);
  await page.getByRole("link", { name: "Bản đồ" }).click();
  const map = page.getByRole("region", { name: "Nguy cơ ngập" });
  const windows = map.getByRole("button", { name: /^\d\d:\d\d – / });
  await expect(windows).toHaveCount(2);
  const area = map.getByRole("combobox", { name: "Tìm khu vực xem nguy cơ ngập" });
  await expect(area).toBeVisible();
  const hours = await windows.first().locator("..").boundingBox();
  expect((await area.boundingBox())!.y - hours!.y - hours!.height).toBeGreaterThanOrEqual(14);
  const popup = map.locator(".flood-popup");
  const pin = map.getByRole("button", { name: "Bến Nghé · Có dự báo" });
  await expect(pin).toBeVisible({ timeout: 10000 });
  await expect(map.locator(".flood-area")).toHaveCount(3);
  await expect(map).not.toContainText(/Từ 30%|Nguyên nhân|đoạn đường/);
  await pin.click({ position: { x: 6, y: 18 } });
  await expect(popup).toContainText("Bến Nghé");
  await expect(popup).toContainText("Ước tính ngập cao nhất trong 1 km");
  await expect(popup).toContainText("Trong 3 giờ · Chưa hiệu chỉnh");
  await expect(popup.locator("b")).toHaveText(mode === "demo" ? "96%" : "1,17%");
  await popup.locator("button").click();
  await expect(popup).toHaveCount(0);
  await chooseLocation(area, L1);
  await windows.nth(1).click();
  await expect(popup.locator("b")).toHaveText(mode === "demo" ? "50%" : "<0,01%");
  await chooseLocation(area, L2);
  await expect(popup).toContainText("Thủ Đức");
  await expect(popup.locator("b")).toHaveText(mode === "demo" ? "71%" : "<100%");
  await chooseLocation(area, L3);
  await expect(popup).toContainText("Chưa có dữ liệu trong bán kính 1 km");
  await expect(popup).not.toContainText("%");
  await expect(page).toHaveURL(APP_URL + "/app/map");
  const beforeGPS = requests.length;
  await page.context().grantPermissions(["geolocation"]);
  await page.context().setGeolocation({ longitude: 106.699123, latitude: 10.781234 });
  await map.getByRole("button", { name: "Dùng vị trí của tôi" }).click();
  await expect(popup).toContainText("Bến Nghé");
  await page.context().setGeolocation({ longitude: 105, latitude: 12 });
  await map.getByRole("button", { name: "Dùng vị trí của tôi" }).click();
  await expect(map).toContainText("Không tìm thấy tâm khu vực trong bán kính 10 km");
  await expect(popup).toHaveCount(0);
  expect(requests).toHaveLength(beforeGPS);
  if (mode === "demo") {
    await expect(map).toContainText("Minh họa · Nguy cơ giả lập");
    expect(requests).toHaveLength(0);
  } else {
    await expect(map).not.toContainText("giả lập");
    // React development mode may restart the initial effect.
    expect([...new Set(requests.map(url => url.search))]).toEqual(["?areas=1&window=current", "?areas=1&window=next"]);
    if (mode === "live") expect(requests).toHaveLength(2);
    unavailable = true;
    await windows.first().click();
    await expect(map).toContainText("Chưa có dự báo cho khung giờ này");
    await expect(pin).toHaveCount(0);
    for (const query of ["areas=1", "areas=1&window=tomorrow", "areas=1&window=current&window=next", "areas=1&window=current&q=x"]) {
      expect((await page.request.get(`/api/map/flood?${query}`)).status()).toBe(400);
    }
    const result = await page.request.get(requests[0].href);
    expect(result.status()).toBe(200);
    const forecast = await result.json();
    test.info().annotations.push({ type: "Trend", description: forecast ? `Verified snapshot: ${forecast.start}` : "No current snapshot" });
    if (forecast) {
      expect(forecast.items.map((item: { id: string }) => item.id)).toEqual([L1, L2, L3]);
      expect(Object.keys(forecast.items[0]).sort()).toEqual(["id", "latitude", "longitude", "name", "rawEstimate"]);
    }
    if (mode === "live") {
      expect((await page.request.get("/api/map/flood?ranking=1&model=trend&window=current")).status()).toBe(400);
    }
  }
  await map.getByRole("button", { name: "AQI", exact: true }).click();
  await expect(page.getByLabel("Khu vực đang xem")).toHaveValue("Bến Nghé");
  await page.getByLabel("Khu vực đang xem").fill("Thủ Đức");
  await page.getByLabel("Khu vực đang xem").press("Enter");
  await expect(page).toHaveURL(APP_URL + "/app");
  await expect(page.getByLabel("Khu vực đang xem")).toHaveValue("Thủ Đức");
});

test("TC-03-04 map without a token leaves the supplied history available", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  await page.getByRole("link", { name: "Bản đồ" }).click();
  const map = page.getByRole("region", { name: "Bản đồ khu vực" });
  await expect(map.getByText(/Chưa cấu hình token Mapbox/)).toBeVisible();
  await page.getByRole("link", { name: "Tổng quan" }).click();
  const chart = page.getByRole("region", { name: "PM2.5 theo giờ" });
  await chart.getByRole("button", { name: "Lịch sử" }).click();
  await expect(chart.getByRole("img", { name: /Xu hướng PM2.5/ })).toBeVisible();
  await expect(chart.getByText(/PM2\.5 \(µg\/m³\)/)).toBeVisible();
  await expect(chart).not.toContainText(/Open-Meteo|CAMS|Phát hành lúc/);
});

for (const variant of [
  { id: "TC-10-01", label: "at three hours", ageSeconds: 10_800, stale: false },
  { id: "TC-10-01", label: "older than three hours", ageSeconds: 10_801, stale: true },
  { id: "TC-10-05", label: "missing valid time", ageSeconds: null, stale: false },
]) {
  test(`${variant.id} shows only the applicable AQ freshness warning when ${variant.label}`, async ({ page }) => {
    const now = Math.floor(Date.now() / 60_000) * 60_000;
    const validity = variant.ageSeconds === null ? null : now - variant.ageSeconds * 1000;
    const fetched = now - 5 * 60_000;
    await page.clock.setFixedTime(new Date(now));
    await page.route("**/api/air-quality/current?*", route => route.fulfill({ json: {
      us_aqi: 62, pm2_5: 18.4, source: "open-meteo", data_type: "modeled",
      valid_at: validity === null ? null : new Date(validity).toISOString(), fetched_at: new Date(fetched).toISOString(),
    } }));
    await login(page);
    await waitForDashboard(page);
    const air = page.getByRole("region", { name: "Chất lượng không khí" });
    await expect(air).toContainText("PM2.5 18,4 µg/m³");
    await expect(air).not.toContainText(/\d\d:\d\d|hiệu lực|UTC\+7|Open-Meteo/i);
    await expect(air.getByText(/Dữ liệu cũ/)).toHaveCount(variant.stale ? 1 : 0);
  });
}
