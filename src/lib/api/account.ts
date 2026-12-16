import type { User } from "@supabase/supabase-js";

export function accountName(user: User, saved?: string | null) {
  const meta = user.user_metadata;
  const google = user.app_metadata.provider === "google";
  for (const value of [saved, meta.user_name, meta.preferred_username, meta.username,
    google && meta.full_name, google && meta.name, user.email]) {
    if (typeof value !== "string") continue;
    const name = value.trim().replace(/^([^@\s]+)@[^@\s]+$/, "$1");
    if (name) return name;
  }
  return "";
}

export function accountAvatar(user: User) {
  for (const value of [user.user_metadata.avatar_url, user.user_metadata.picture]) {
    if (typeof value !== "string") continue;
    const url = URL.parse(value);
    if (url?.protocol === "https:" && !url.username && !url.password && !url.port &&
        /(^|\.)googleusercontent\.com$/.test(url.hostname)) return url.href;
  }
}
