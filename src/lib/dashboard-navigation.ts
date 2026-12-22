export const dashboardPages = [
  { href: "/app", label: "Tổng quan" },
  { href: "/app/map", label: "Bản đồ" },
  { href: "/app/thresholds", label: "Ngưỡng của tôi" },
  { href: "/app/saved-locations", label: "Khu vực đã lưu" },
] as const;

export function legacyDashboardPath(hash: string) {
  if (hash === "#app-notifications") return "/app/notifications";
  return dashboardPages.find(page => page.href !== "/app" && hash === `#app-${page.href.slice(5)}`)?.href;
}
