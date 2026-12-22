import { notFound, redirect } from "next/navigation";
import { getViewer } from "@/lib/auth/authorization";
import { dashboardPages } from "@/lib/dashboard-navigation";
import { DashboardExperience } from "../../_components/experience/dashboard-experience";

type Props = { params: Promise<{ section?: string[] }> };

async function dashboardPage({ params }: Props) {
  const { section = [] } = await params;
  const href = ["/app", ...section].join("/");
  if (href === "/app/notifications") {
    const viewer = await getViewer();
    redirect(viewer.user ? "/app#app-notifications" : "/auth?next=/app/notifications");
  }
  const page = dashboardPages.find(item => item.href === href);
  if (!page) notFound();
  return page;
}

export async function generateMetadata(props: Props) {
  const page = await dashboardPage(props);
  return { title: page.href === "/app" ? "Điều kiện hôm nay" : page.label };
}

export default async function AppPage(props: Props) {
  const page = await dashboardPage(props);
  const viewer = await getViewer();
  if (!viewer.user) redirect(`/auth?next=${page.href}`);
  return <DashboardExperience page={page} />;
}
