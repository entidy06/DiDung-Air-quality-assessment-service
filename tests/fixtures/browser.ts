import { expect, type BrowserContext, type Locator, type Page } from "@playwright/test";
import { APP_URL, locations, PASSWORD, SUPABASE_URL, users } from "./supabase";

export async function isolateBrowser(context: BrowserContext) {
  await context.route("**/*", route => {
    const origin = new URL(route.request().url()).origin;
    return [APP_URL, SUPABASE_URL].includes(origin) ? route.fallback() : route.abort();
  });
}

export async function enterCredentials(page: Page, user: keyof typeof users, password = PASSWORD) {
  await page.getByLabel("Email").fill(users[user].email);
  await page.getByLabel("Mật khẩu").fill(password);
}

export async function login(page: Page, user: keyof typeof users = "A", path = "/auth") {
  await page.goto(path);
  await enterCredentials(page, user);
  await page.getByRole("button", { name: "Đăng nhập", exact: true }).click();
  await expect(page).toHaveURL(user === "ADM" ? /\/admin$/ : /\/app(?:[?#].*)?$/);
}

export async function waitForDashboard(page: Page) {
  await expect(page.getByRole("heading", { name: "Điều kiện hôm nay" })).toBeVisible();
  await expect(page.getByLabel("Khu vực đang xem")).toBeEnabled();
}

export async function chooseLocation(field: Locator, id: string) {
  const location = locations.find(item => item.id === id)!;
  await field.fill(location.name);
  await field.press("Enter");
  await expect(field).toHaveValue(location.name);
  await expect(field).toHaveAttribute("aria-expanded", "false");
}
