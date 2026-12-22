import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  experimental: {
    agentUpgrade: "security",
  },
  // Live reads rotating Trend snapshots from the server, not a frozen research tree.
  outputFileTracingExcludes: { "/api/map/flood": ["./didung-flood-ml/**/*"] },
};

export default nextConfig;
