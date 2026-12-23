import { expect, test, type Page } from "@playwright/test";
import { chooseLocation, isolateBrowser, login, waitForDashboard } from "./fixtures/browser";
import { APP_URL, L1, L2, L3 } from "./fixtures/supabase";

test.beforeEach(({ context }) => isolateBrowser(context));
test.use({ reducedMotion: "reduce" });

test("TC-02-02 SCR-03 offers a PM2.5/US AQI metric switch", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  const trend = page.getByRole("region", { name: /theo giờ$/ });
  await expect(trend.getByRole("button", { name: "PM2.5", pressed: true })).toBeVisible();
  await trend.getByRole("button", { name: "US AQI" }).click();
  await expect(trend.getByRole("heading")).toHaveText("US AQI theo giờ");
});

test("TC-UI-06/12 · TC-03-03 history follows the selected area and window", async ({ page }, info) => {
  const withMap = process.env.FLOOD_E2E === "off";
  if (withMap) {
    await page.route("https://api.mapbox.com/styles/v1/**", route => route.fulfill({
      json: { version: 8, sources: {}, layers: [{ id: "base", type: "background" }] },
    }));
    await page.route("**/api/map/snapshot", async route => {
      const data = await (await route.fetch()).json();
      const area = data.items.find((item: { location_id: string }) => item.location_id === L2);
      area.us_aqi = 72;
      area.valid_at = new Date(Date.now() - 1_800_000).toISOString();
      await route.fulfill({ json: data });
    });
  }
  await login(page);
  await waitForDashboard(page);
  const field = page.getByLabel("Khu vực đang xem");
  await chooseLocation(field, L1);
  await page.getByRole("link", { name: "Bản đồ" }).click();
  const map = page.getByRole("region", { name: "Bản đồ khu vực" });
  if (withMap) {
    await map.getByRole("button", { name: "Close popup" }).click();
    await map.locator(".mapboxgl-marker").nth(1).click();
    const popup = map.locator(".mapboxgl-popup").filter({ hasText: "Thủ Đức" });
    await expect(popup).toContainText("US AQI 72");
    await expect(popup).not.toContainText(/UTC\+7|\d\d:\d\d|Dữ liệu cũ/);
    await popup.getByRole("button", { name: "Chọn khu vực" }).click();
  } else {
    await expect(map).toContainText("Chưa cấu hình token Mapbox");
    await chooseLocation(field, L2);
  }
  await expect(page).toHaveURL(APP_URL + "/app");
  await expect(field).toHaveValue("Thủ Đức");
  await expect(page.getByRole("region", { name: "Chất lượng không khí" }).getByText("122", { exact: true })).toBeVisible();
  const trend = page.getByRole("region", { name: /theo giờ$/ });
  await trend.getByRole("button", { name: "US AQI" }).click();
  const queries = [];
  for (const [button, hours] of [["Lịch sử", 24], ["48 giờ", 48], ["7 ngày", 168]] as const) {
    const response = page.waitForResponse("**/api/air-quality/history?*");
    await trend.getByRole("button", { name: button }).click();
    const res = await response;
    expect(res.ok()).toBe(true);
    const params = Object.fromEntries(new URL(res.url()).searchParams);
    queries.push(params);
    expect(params.locationId).toBe(L2);
    expect(Date.parse(params.to) - Date.parse(params.from)).toBe(hours * 3_600_000);
    await expect(field).toHaveValue("Thủ Đức");
    await expect(trend.getByRole("img", { name: /Xu hướng US AQI/ })).toBeVisible();
    await expect(trend).toContainText("US AQI · Thủ Đức");
    await expect(trend.locator("svg text")).toHaveCount(5);
    await expect(trend.locator("desc")).toContainText(": 61");
    await expect(trend.locator("desc")).not.toContainText(": 33");
    expect((await trend.locator("desc").textContent())?.includes(": 91")).toBe(hours >= 48);
    await trend.screenshot({ path: info.outputPath(`DID-130-${hours}h.png`) });
  }
  await info.attach("history-queries", { body: JSON.stringify(queries), contentType: "application/json" });
  await chooseLocation(field, L1);
  await expect(trend).toContainText("US AQI · Bến Nghé");
  await expect(trend.locator("desc")).toContainText(": 33");
  await expect(trend.locator("desc")).not.toContainText(": 61");
  await expect(trend.getByRole("button", { name: "7 ngày", pressed: true })).toBeVisible();
});

test("TC-06-04 rejects invalid threshold values on the web and saves valid ones", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  const requests: unknown[] = [];
  await page.route("**/api/me/thresholds", route => {
    if (route.request().method() === "POST") requests.push(route.request().postDataJSON());
    return route.fallback();
  });
  await page.getByRole("link", { name: "Ngưỡng của tôi" }).click();
  const form = page.getByRole("region", { name: "Ngưỡng của tôi" });
  const metric = form.getByRole("combobox", { name: "Chỉ số" });
  const input = form.getByRole("spinbutton", { name: "Ngưỡng" });
  const save = form.getByRole("button", { name: "Thêm ngưỡng" });

  for (const [type, invalid, valid] of [["aqi", ["0", "-1", "10.5"], "1"], ["pm25", ["0", "-0.1", "0.15"], "0.1"]] as const) {
    await metric.selectOption(type);
    for (const value of invalid) {
      await input.fill(value);
      expect(await input.evaluate((node: HTMLInputElement) => node.checkValidity())).toBe(false);
      await save.click();
    }
    await input.fill(valid);
    expect(await input.evaluate((node: HTMLInputElement) => node.checkValidity())).toBe(true);
    const saved = page.waitForResponse(result =>
      new URL(result.url()).pathname === "/api/me/thresholds" && result.request().method() === "POST");
    await save.click();
    expect((await saved).status()).toBe(201);
  }
  expect(requests).toEqual([
    expect.objectContaining({ metric: "aqi", threshold_value: 1 }),
    expect.objectContaining({ metric: "pm25", threshold_value: 0.1 }),
  ]);
});

test.describe("UC-05 saved locations", () => {
  const path = "/api/me/locations";
  const card = (page: Page) => page.getByRole("region", { name: "Khu vực đã lưu" });

  async function seedLocations(page: Page, ...ids: string[]) {
    const result = await page.request.get(path);
    expect(result.status()).toBe(200);
    const saved: { id: string }[] = await result.json();
    for (const { id } of saved) expect((await page.request.delete(`${path}/${id}`)).status()).toBe(204);
    for (const location_id of ids) expect((await page.request.post(path, { data: { location_id } })).status()).toBe(201);
    await page.getByRole("link", { name: "Khu vực đã lưu" }).click();
    await expect(page).toHaveURL(APP_URL + "/app/saved-locations");
  }

  test("TC-05-01 saves and restores areas across browser sessions and opens their weather", async ({ page, browser }) => {
    await login(page);
    await seedLocations(page, L1);
    const panel = card(page);
    const picker = panel.getByRole("combobox", { name: "Khu vực", exact: true });
    await picker.fill("thu duc");
    await panel.getByRole("option", { name: "Thủ Đức" }).click();
    await panel.getByRole("button", { name: "Thêm khu vực" }).click();
    await expect(panel.getByRole("button", { name: "Thủ Đức", exact: true })).toBeVisible();

    const alice = await browser.newContext({ baseURL: APP_URL });
    const bob = await browser.newContext({ baseURL: APP_URL });
    try {
      await Promise.all([isolateBrowser(alice), isolateBrowser(bob)]);
      const alicePage = await alice.newPage();
      const bobPage = await bob.newPage();
      await login(alicePage);
      const selected = alicePage.getByLabel("Khu vực đang xem");
      await chooseLocation(selected, L2);
      await alicePage.getByRole("link", { name: "Khu vực đã lưu" }).click();
      await login(bobPage, "B");
      await seedLocations(bobPage, L3);
      await expect(card(alicePage).getByRole("listitem")).toHaveCount(2);
      await expect(card(alicePage).getByRole("button", { name: "Bến Nghé", exact: true })).toBeVisible();
      await expect(card(alicePage).getByRole("button", { name: "Thủ Đức", exact: true })).toBeVisible();
      await expect(card(bobPage).getByRole("listitem")).toHaveCount(1);
      await expect(card(bobPage).getByRole("listitem")).toContainText("Khu chưa có dữ liệu");
      await expect(card(bobPage).getByRole("button", { name: "Thủ Đức", exact: true })).toHaveCount(0);

      const weatherFixture = { precipitation_probability: 30, relative_humidity: 74, wind_speed: 9,
        precipitation: 0, source: "Open-Meteo", valid_at: new Date().toISOString() };
      await alicePage.route(url => url.pathname === "/api/weather/current" && url.searchParams.get("locationId") === L1,
        route => route.fulfill({ json: weatherFixture }));
      const area = card(alicePage).getByRole("button", { name: "Bến Nghé", exact: true });
      await expect(area).toHaveAttribute("aria-expanded", "false");
      await area.click();
      await expect(card(alicePage).getByRole("heading", { name: "Thời tiết tại Bến Nghé" })).toBeVisible();
      await expect(card(alicePage)).toContainText("74%");
      await expect(card(alicePage)).toContainText("Open-Meteo");
      await card(alicePage).getByRole("button", { name: "Thủ Đức", exact: true }).click();
      await expect(area).toHaveAttribute("aria-expanded", "false");
      await expect(card(alicePage)).toContainText("Chưa có dữ liệu thời tiết cho khu vực này.");
      await alicePage.getByRole("link", { name: "Tổng quan" }).click();
      await expect(selected).toHaveValue("Thủ Đức");
    } finally {
      await Promise.all([alice.close(), bob.close()]);
    }
  });

  test("TC-05-02 edits and then removes a saved area from the dashboard", async ({ page }) => {
    await login(page);
    await seedLocations(page, L1, L2);
    const panel = card(page);
    await panel.getByRole("searchbox").fill("ben nghe");
    await expect(panel.getByRole("listitem")).toHaveCount(1);
    await panel.getByRole("button", { name: "Sửa Bến Nghé" }).click();
    await chooseLocation(panel.getByRole("combobox", { name: "Sửa Bến Nghé" }), L3);
    await panel.getByRole("button", { name: "Lưu thay đổi" }).click();
    await expect(panel.getByRole("listitem").filter({ hasText: "Khu chưa có dữ liệu" })).toBeVisible();
    await page.reload();
    await panel.getByRole("button", { name: "Xóa Khu chưa có dữ liệu" }).click();
    await expect(panel.getByRole("status").filter({ hasText: "Đã xóa khu vực." })).toBeVisible();
    await page.reload();
    await expect(panel.getByRole("listitem")).toHaveCount(1);
    await expect(panel).toContainText("Thủ Đức");
  });

  test("TC-05-03 offers active, unsaved locations from the dashboard editor", async ({ page }) => {
    await login(page);
    await seedLocations(page, L1, L2);
    const panel = card(page);
    const picker = panel.getByRole("combobox", { name: "Khu vực", exact: true });
    await picker.click();
    await expect(panel.getByRole("option")).toHaveText(["Khu chưa có dữ liệu"]);
    await picker.press("Escape");
    await expect(panel.getByRole("button", { name: "Thêm khu vực" })).toBeDisabled();
    await panel.getByRole("button", { name: "Sửa Thủ Đức" }).click();
    const editPicker = panel.getByRole("combobox", { name: "Sửa Thủ Đức" });
    await expect(editPicker).toHaveValue("Thủ Đức");
    await editPicker.click();
    await expect(panel.getByRole("option", { name: "Bến Nghé" })).toHaveCount(0);
    await expect(panel.getByRole("button", { name: "Lưu thay đổi" })).toBeDisabled();
  });

  test("TC-05-05 shows a save error and retains the saved list through reload", async ({ page }) => {
    await login(page);
    await seedLocations(page, L1);
    await page.route(`**${path}`, route => route.request().method() === "POST"
      ? route.fulfill({ status: 500, json: { error: "Không lưu được thay đổi. Hãy thử lại." } }) : route.fallback());
    const panel = card(page);
    await chooseLocation(panel.getByRole("combobox", { name: "Khu vực", exact: true }), L2);
    await panel.getByRole("button", { name: "Thêm khu vực" }).click();
    await expect(panel.getByRole("alert")).toHaveText("Không lưu được thay đổi. Hãy thử lại.");
    await expect(panel.getByRole("listitem")).toHaveCount(1);
    await expect(panel).toContainText("Bến Nghé");
    await page.reload();
    await expect(panel.getByRole("listitem")).toHaveCount(1);
    await expect(panel).toContainText("Bến Nghé");
  });
});

test("TC-07-05 opens the notification center from its protected entry point", async ({ page }) => {
  await login(page);
  let read = false;
  await page.route("**/api/me/notifications", route => route.fulfill({ json: {
    unread_count: read ? 0 : 1,
    items: [{ id: "notice", title: "AQI vượt ngưỡng", body: "US AQI 112", created_at: new Date().toISOString(), is_read: read }],
  } }));
  await page.route("**/api/me/notifications/notice/read", route => {
    read = route.request().method() === "PATCH";
    return route.fulfill({ status: 204 });
  });
  await page.goto("/notifications");
  await expect(page).toHaveURL(APP_URL + "/app");
  await expect(page.getByRole("heading", { name: "Thông báo" })).toBeVisible({ timeout: 2_500 });
  await expect(page.getByText("1 chưa đọc")).toBeVisible();
  await expect(page.locator(".inbox-bell span")).toHaveText("1");
  await page.getByRole("button", { name: "Đánh dấu đã đọc" }).click();
  await expect(page.getByText("0 chưa đọc")).toBeVisible();
  await expect(page.locator(".inbox-bell span")).toHaveCount(0);
});

test("TC-09-02 credits data providers once below the overview and AQI map", async ({ page }) => {
  await login(page);
  await waitForDashboard(page);
  await chooseLocation(page.getByLabel("Khu vực đang xem"), L1);
  const trend = page.getByRole("region", { name: "PM2.5 theo giờ" });
  await trend.getByRole("button", { name: "Lịch sử" }).click();
  await expect(trend.getByRole("img")).toBeVisible();
  await expect(trend).not.toContainText(/Open-Meteo|CAMS/);
  await expect(page.getByText("Nguồn: Open-Meteo · CAMS")).toBeVisible();
  await page.getByRole("link", { name: "Bản đồ" }).click();
  const map = page.getByRole("region", { name: "Bản đồ khu vực" });
  await expect(map.getByText("Nguồn: Open-Meteo · CAMS")).toBeVisible();
  await expect(map.getByRole("link", { name: "Open-Meteo" })).toBeVisible();
  await expect(map.getByRole("link", { name: "CAMS" })).toBeVisible();
});

test("TC-UI-07 / TC-09-03 first view uses PM2.5 hours +1 to +6 of the verified run", async ({ page }, info) => {
  const issue = "2026-12-03T01:00:00Z";
  const items = [-1, 0, 1, 2, 3, 4, 5, 6, 7, 12].map((h, i) => ({
    valid_at: new Date(Date.parse(issue) + h * 3_600_000).toISOString(), us_aqi: 71, pm2_5: [13, 14, 18, 19, 20, 22, 24, 26, 31, 36][i],
  }));
  await page.route("**/api/air-quality/forecast?*", route => {
    const query = new URL(route.request().url()).searchParams;
    expect(query.get("anchor")).toBe("issue_time");
    expect(query.get("hours")).toBe("6");
    return route.fulfill({ json: { data_type: "modeled", issue_time: issue, fetched_at: "2026-12-03T02:45:00Z", items } });
  });
  await login(page);
  await waitForDashboard(page);
  const trend = page.getByRole("region", { name: /theo giờ$/ });
  await expect(trend.getByRole("button", { name: "Dự báo", pressed: true })).toBeVisible();
  await expect(trend.getByRole("img", { name: "Xu hướng PM2.5" })).toBeVisible();
  await expect(trend).not.toContainText(/Phát hành lúc|Open-Meteo|CAMS/);
  await expect(trend).toContainText("PM2.5 (µg/m³) · Bến Nghé");
  await expect(trend.locator("svg text")).toHaveText(["09:00", "10:00", "11:00", "12:00", "13:00", "14:00"]);
  await expect(trend.locator("circle title")).toHaveText([18, 19, 20, 22, 24, 26].map(v => new RegExp(`: ${v} µg/m³$`)));
  await trend.screenshot({ path: info.outputPath("DID-133-default.png") });
  await trend.getByRole("button", { name: "US AQI" }).click();
  await expect(trend.getByRole("img", { name: /Xu hướng US AQI/ })).toBeVisible();
  await expect(trend.locator("circle")).toHaveCount(6);
});

test("TC-UI-08 / TC-09-03 missing release and missing hours never create readings", async ({ page }, info) => {
  let issue: string | null = null;
  await page.route("**/api/air-quality/forecast?*", route => route.fulfill({ json: {
    issue_time: issue, fetched_at: "2026-12-03T02:45:00Z", items: [
      { valid_at: "2026-12-03T02:00:00Z", pm2_5: 0 }, { valid_at: "2026-12-03T04:00:00Z", pm2_5: 19 },
    ],
  } }));
  await login(page);
  await waitForDashboard(page);
  const trend = page.getByRole("region", { name: "PM2.5 theo giờ" });
  await expect(trend).toContainText("Thời điểm phát hành không khả dụng.");
  await expect(trend.getByRole("img")).toHaveCount(0);
  await expect(trend).not.toContainText("09:45");
  await trend.screenshot({ path: info.outputPath("DID-133-unknown.png") });
  issue = "2026-12-03T01:00:00Z";
  await page.reload();
  await expect(trend.locator("circle")).toHaveCount(2);
  await expect(trend.locator("svg text")).toHaveCount(6);
  await expect(trend.locator("path").last()).toHaveAttribute("d", /^M[^L]+M[^L]+$/);
});

test("TC-09-04 missing valid time stays unknown on the Open-Meteo dashboard", async ({ page }) => {
  await page.route("**/api/air-quality/current?*", route => route.fulfill({ json: {
    us_aqi: 62, pm2_5: 18.4, source: null, data_type: "modeled",
    valid_at: null, fetched_at: "2026-12-03T02:45:00Z",
  } }));
  await login(page);
  await waitForDashboard(page);
  const air = page.getByRole("region", { name: "Chất lượng không khí" });
  await expect(air).toContainText("PM2.5 18,4 µg/m³");
  await expect(air).not.toContainText(/Open-Meteo|CAMS|Dữ liệu cũ|hiệu lực/);
  await expect(air.getByText(/09:45/)).toHaveCount(0, { timeout: 2_500 });
});

test("TC-10-04 retries a failed card and restores its data", async ({ page }) => {
  let attempts = 0;
  await page.route("**/api/air-quality/current?*", route => {
    attempts++;
    if (attempts === 1) return route.fulfill({ status: 500, json: { error: "Fixture unavailable" } });
    return route.fulfill({ json: { us_aqi: 62, pm2_5: 18.4, source: "open-meteo", data_type: "modeled",
      valid_at: "2026-12-03T02:00:00Z", fetched_at: "2026-12-03T02:45:00Z" } });
  });
  await login(page);
  await waitForDashboard(page);
  const air = page.getByRole("region", { name: "Chất lượng không khí" });
  await expect(air.getByRole("alert")).toBeVisible();
  await air.getByRole("button", { name: /^(?:Thử lại|Làm mới)(?:\s.*)?$/i }).click({ timeout: 2_500 });
  await expect(air.getByText("62", { exact: true })).toBeVisible();
  expect(attempts).toBe(2);
});

test("TC-13-01 shows the fixture guidance for unhealthy AQI and identifies general advice", { tag: "@optional" }, async ({ page }) => {
  await page.route("**/api/air-quality/current?*", route => route.fulfill({ json: { us_aqi: 151, pm2_5: 32,
    source: "open-meteo", data_type: "modeled", valid_at: "2026-12-03T02:00:00Z", fetched_at: "2026-12-03T02:45:00Z" } }));
  await page.route("**/api/advisories/current?*", route => route.fulfill({ json: { summary: "Cân nhắc rút ngắn thời gian ở ngoài trời",
    action: "Xem lại kế hoạch hoạt động ngoài trời.", note: null, model: "fixture-advice",
    valid_at: "2026-12-03T02:00:00Z" } }));
  await login(page);
  await waitForDashboard(page);
  const air = page.getByRole("region", { name: "Chất lượng không khí" });
  await expect(air.getByText("151", { exact: true })).toBeVisible();
  await expect(air.getByText("xấu", { exact: true })).toBeVisible();
  const advice = page.getByRole("region", { name: "Lời gợi ý" });
  await expect(advice).toContainText("Cân nhắc rút ngắn thời gian ở ngoài trời");
  await expect(advice).toContainText("Gợi ý tổng quát");
});

test("TC-13-02 missing AQI and advice stay unavailable on the dashboard", { tag: "@optional" }, async ({ page }) => {
  await page.route("**/api/air-quality/current?*", route => route.fulfill({ json: { us_aqi: null, pm2_5: null,
    source: "open-meteo", data_type: "modeled", valid_at: "2026-12-03T02:00:00Z", fetched_at: "2026-12-03T02:45:00Z" } }));
  await page.route("**/api/advisories/current?*", route => route.fulfill({ status: 404, json: { error: "Missing advice" } }));
  await login(page);
  await waitForDashboard(page);
  const air = page.getByRole("region", { name: "Chất lượng không khí" });
  await expect(air).toContainText("Chưa có dữ liệu");
  await expect(air.getByText("tốt", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Lời gợi ý" })).toContainText("Chưa có lời gợi ý");
});

test("TC-14-01 guest, standard user and administrator get different admin access", { tag: "@optional" }, async ({ page, browser }) => {
  await page.goto("/admin");
  await expect(page).toHaveURL(APP_URL + "/auth?next=/admin");
  await login(page);
  await page.goto("/admin");
  await expect(page).toHaveURL(APP_URL + "/forbidden");
  const context = await browser.newContext({ baseURL: APP_URL });
  try {
    await isolateBrowser(context);
    const admin = await context.newPage();
    await login(admin, "ADM");
    await expect(admin).toHaveURL(APP_URL + "/admin");
    await expect(admin.getByRole("heading", { name: "Tổng quan", exact: true })).toBeVisible();
  } finally {
    await context.close();
  }
});
