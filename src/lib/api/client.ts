/** 401 cho một mục không khả dụng trong khi phiên vẫn hợp lệ (PA4 TC-T-04). */
export const ITEM_UNAVAILABLE = "ITEM_UNAVAILABLE";

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) { super(message); }
}

/** Model HTTP boundary. Relative URLs keep session cookies on the same origin. */
export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options,
    credentials: "same-origin",
    cache: "no-store",
    headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...options.headers },
  });
  if (response.status === 204) return undefined as T;
  let data: unknown;
  try { data = await response.json(); } catch {
    throw new ApiError(response.status, "Máy chủ trả phản hồi không hợp lệ. Hãy thử lại.");
  }
  if (!response.ok) {
    const body = data && typeof data === "object" ? data as { error?: unknown; code?: unknown } : {};
    const showsServerText = response.status === 400 || (response.status === 401 && body.code === ITEM_UNAVAILABLE);
    const message = showsServerText && typeof body.error === "string" ? body.error
      : response.status === 401 ? "Đăng nhập để sử dụng tính năng này."
      : response.status === 404 ? "Chưa có dữ liệu."
      : "Không xử lý được yêu cầu. Hãy thử lại.";
    throw new ApiError(response.status, message);
  }
  return data as T;
}

export function errorMessage(error: unknown) {
  return error instanceof ApiError ? error.message : "Không kết nối được máy chủ. Hãy thử lại.";
}
