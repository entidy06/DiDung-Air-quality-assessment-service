import { syncFlood } from "@/lib/flood/sync";

export const maxDuration = 60;

export async function POST(request: Request) {
  const secret = process.env.CRON_SECRET;
  if (!secret || request.headers.get("x-cron-secret") !== secret)
    return Response.json({ error: "Unauthorized" }, { status: 401 });
  if (process.env.FLOOD_SYNC_ENABLED !== "true") return new Response(null, { status: 204 });
  try {
    return Response.json(await syncFlood(Date.now()));
  } catch {
    return Response.json({ error: "Chưa hoàn tất đồng bộ dự báo ngập." }, { status: 503 });
  }
}
