import type { createAdminClient } from "./admin";

type SyncLog = {
  source: string;
  started_at: string;
  status: "success" | "partial" | "failed";
  records_synced: number;
  error_message: string | null;
};

export async function writeDataSyncLog(supabase: ReturnType<typeof createAdminClient>, entry: SyncLog) {
  try {
    const { error } = await supabase.from("data_sync_log").insert({
      ...entry,
      finished_at: new Date().toISOString(),
    });
    if (error) console.error("Không ghi được data_sync_log", { source: entry.source, code: error.code });
  } catch {
    console.error("Không ghi được data_sync_log", { source: entry.source });
  }
}
