import { createServer } from "node:http";
import { APP_URL, SUPABASE_URL, createSupabaseFixture } from "./supabase.ts";

const fixture = createSupabaseFixture(new Date().toISOString());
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
