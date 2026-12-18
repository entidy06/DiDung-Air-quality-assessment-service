import { createServer } from "node:http";
import { APP_URL, SUPABASE_URL, createSupabaseFixture, L1, L2, reading } from "./supabase.ts";

const now = new Date().toISOString();
const fixture = createSupabaseFixture(now);
fixture.tables.air_quality_model.push(reading(L1, 33, 6, 10, now), reading(L2, 61, 6, 18, now),
  reading(L2, 91, 25, 24, now), reading(L2, 75, 120, 21, now));
createServer(async (incoming, outgoing) => {
  const cors = {
    "access-control-allow-origin": APP_URL,
    "access-control-expose-headers": "X-Supabase-Api-Version",
    "access-control-allow-methods": "GET, POST, PATCH, DELETE, HEAD, OPTIONS",
    "access-control-allow-headers": incoming.headers["access-control-request-headers"] ?? "*",
  };
  try {
    const chunks = [];
    for await (const chunk of incoming) chunks.push(Buffer.from(chunk));
    const request = new Request(new URL(incoming.url ?? "/", SUPABASE_URL), {
      method: incoming.method,
      headers: new Headers(Object.entries(incoming.headers).flatMap(([key, value]) => value ? [[key, String(value)]] : [])),
      body: chunks.length ? Buffer.concat(chunks) : undefined,
    });
    const response = await fixture.fetch(request);
    outgoing.writeHead(response.status, { ...Object.fromEntries(response.headers), ...cors });
    outgoing.end(Buffer.from(await response.arrayBuffer()));
  } catch (error) {
    console.error(error);
    outgoing.writeHead(500, cors);
    outgoing.end();
  }
}).listen(Number(new URL(SUPABASE_URL).port), "127.0.0.1");
